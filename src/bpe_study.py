"""Merge-list-free BPE encoders, prompt metrics and prompt scoring for the Qwen2 byte-level BPE tokenizer.

Encoders follow Sawada and Goyal (EMNLP 2025): left to right (Section 2.3), maximal compression
(Algorithm 1), merge shuffle and character level (Section 3.2). Every encoder works per pretoken after
the tokenizer's own NFC normalizer and pretokenizer, so all encodings decode to the same bytes.
"""
import json
import math
import random

from tokenizers import Tokenizer

START_TOKEN = "<|endoftext|>"


class Encoders:
    def __init__(self, tokenizer_path, shuffle_seed=0):
        with open(tokenizer_path, encoding="utf-8") as f:
            spec = json.load(f)
        self.tok = Tokenizer.from_str(json.dumps(spec))
        self.vocab = self.tok.get_vocab(with_added_tokens=False)
        self.max_len = max(len(t) for t in self.vocab)
        self.ranks = {tuple(m.split(" ")) if isinstance(m, str) else tuple(m): i
                      for i, m in enumerate(spec["model"]["merges"])}
        shuffled = dict(spec)
        shuffled["model"] = dict(spec["model"])
        merges = list(spec["model"]["merges"])
        random.Random(shuffle_seed).shuffle(merges)
        shuffled["model"]["merges"] = merges
        self.shuffled_tok = Tokenizer.from_str(json.dumps(shuffled))
        self.start_id = self.tok.token_to_id(START_TOKEN)

    def pretokens(self, text):
        normalized = self.tok.normalizer.normalize_str(text)
        return [p for p, _ in self.tok.pre_tokenizer.pre_tokenize_str(normalized)]

    def standard(self, text):
        return self.tok.encode(text, add_special_tokens=False).ids

    def merge_shuffle(self, text):
        return self.shuffled_tok.encode(text, add_special_tokens=False).ids

    def merge_reimplemented(self, text):
        """Rank-ordered merges written out by hand; tests check it equals `standard`."""
        out = []
        for word in self.pretokens(text):
            symbols = list(word)
            while len(symbols) > 1:
                pairs = {(symbols[i], symbols[i + 1]) for i in range(len(symbols) - 1)}
                best = min(pairs, key=lambda p: self.ranks.get(p, math.inf))
                if best not in self.ranks:
                    break
                merged, i = [], 0
                while i < len(symbols):
                    if i < len(symbols) - 1 and (symbols[i], symbols[i + 1]) == best:
                        merged.append(symbols[i] + symbols[i + 1])
                        i += 2
                    else:
                        merged.append(symbols[i])
                        i += 1
                symbols = merged
            out.extend(self.vocab[s] for s in symbols)
        return out

    def left_to_right(self, text):
        out = []
        for word in self.pretokens(text):
            i = 0
            while i < len(word):
                for j in range(min(len(word), i + self.max_len), i, -1):
                    if word[i:j] in self.vocab:
                        out.append(self.vocab[word[i:j]])
                        i = j
                        break
                else:
                    raise KeyError(f"no vocabulary entry starts {word[i:]!r}")
        return out

    def maximal_compression(self, text):
        out = []
        for word in self.pretokens(text):
            n = len(word)
            dp = [None] * (n + 1)
            dp[0] = []
            for i in range(n):
                if dp[i] is None:
                    continue
                for j in range(i, min(n, i + self.max_len)):
                    piece = word[i:j + 1]
                    if piece in self.vocab:
                        candidate = dp[i] + [self.vocab[piece]]
                        # strict comparison keeps the first-found encoding on ties, as in Algorithm 1
                        if dp[j + 1] is None or len(candidate) < len(dp[j + 1]):
                            dp[j + 1] = candidate
            if dp[n] is None:
                raise KeyError(f"no encoding for {word!r}")
            out.extend(dp[n])
        return out

    def character_level(self, text):
        return [self.vocab[ch] for word in self.pretokens(text) for ch in word]

    def word_initial_mask(self, text):
        """For character-level ids: True where the character opens its pretoken."""
        return [k == 0 for word in self.pretokens(text) for k in range(len(word))]

    def decode(self, ids):
        return self.tok.decode(ids, skip_special_tokens=False)

    def encode_all(self, text):
        return {"standard": self.standard(text), "left_to_right": self.left_to_right(text),
                "maximal_compression": self.maximal_compression(text),
                "merge_shuffle": self.merge_shuffle(text), "character_level": self.character_level(text)}


def jaccard_distance(a, b):
    sa, sb = set(a), set(b)
    union = sa | sb
    return 1.0 - len(sa & sb) / len(union) if union else 0.0


def levenshtein(a, b):
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def normalized_edit(a, b):
    longest = max(len(a), len(b))
    return levenshtein(a, b) / longest if longest else 0.0


class Scorer:
    """Negative log-likelihood of each prompt token under a causal LM, after one start token."""

    def __init__(self, model_dir, start_id, threads=None):
        import torch
        from transformers import AutoModelForCausalLM
        if threads:
            torch.set_num_threads(threads)
        self.torch = torch
        self.model = AutoModelForCausalLM.from_pretrained(model_dir, dtype=torch.float32)
        self.model.eval()
        self.start_id = start_id

    def token_nll(self, ids):
        torch = self.torch
        x = torch.tensor([[self.start_id] + list(ids)])
        with torch.no_grad():
            logits = self.model(x).logits[0, :-1].float()
        logp = torch.log_softmax(logits, dim=-1)
        return (-logp.gather(1, x[0, 1:].unsqueeze(1)).squeeze(1)).tolist()


def prompt_scores(nll, n_bytes):
    total = sum(nll)
    return {"n_tokens": len(nll), "total_nats": total, "per_token_ppl": math.exp(total / len(nll)),
            "bits_per_byte": total / math.log(2) / n_bytes}
