import itertools
import json
import os
import sys

import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
import bpe_study as B  # noqa: E402

TOKENIZER = os.path.join(PKG, "private", "raw", "hf", "Qwen2-0.5B-Instruct.tokenizer.json")
SAMPLES = [
    "We quantize the weights of a 7B model.",
    "Galaxies at z > 2 show (on average) 3.5 times more star formation; see Fig. 4.",
    "Naïve café résumé: ünïcode and  double  spaces\nnew line.",
]


@pytest.fixture(scope="module")
def enc():
    return B.Encoders(TOKENIZER)


def dev_prompts():
    with open(os.path.join(PKG, "data", "prompts.jsonl")) as f:
        return [r["prompt"] for r in map(json.loads, f) if r["split"] == "dev"]


def test_reimplemented_merges_match_hf(enc):
    for text in SAMPLES + dev_prompts():
        assert enc.merge_reimplemented(text) == enc.standard(text)


def test_every_encoder_decodes_to_the_same_text(enc):
    for text in SAMPLES + dev_prompts()[:10]:
        target = enc.decode(enc.standard(text))
        for name, ids in enc.encode_all(text).items():
            assert enc.decode(ids) == target, name


def test_paper_example_quantize(enc):
    word = "quantize"
    ltr = [enc.tok.id_to_token(i) for i in enc.left_to_right(word)]
    mc = [enc.tok.id_to_token(i) for i in enc.maximal_compression(word)]
    assert "".join(ltr) == "".join(mc) == word
    assert len(mc) <= len(ltr)


def test_maximal_compression_is_minimal(enc):
    for word in ["Ġquantize", "Ġunderstanding", "ĠSawada", "Ġ1234"]:
        best = len(enc.maximal_compression(word.replace("Ġ", " ")))
        n = len(word)
        brute = min(
            len(cuts) + 1
            for k in range(n)
            for cuts in itertools.combinations(range(1, n), k)
            if all(word[a:b] in enc.vocab for a, b in zip((0,) + cuts, cuts + (n,)))
        )
        assert best == brute


def test_character_level_mask_lengths(enc):
    text = SAMPLES[1]
    assert len(enc.word_initial_mask(text)) == len(enc.character_level(text))


def test_metrics_known_values():
    assert B.levenshtein([1, 2, 3], [1, 3]) == 1
    assert B.levenshtein([], [5, 6]) == 2
    assert B.levenshtein([1, 2, 3, 4], [2, 1, 3, 5]) == 3
    assert B.normalized_edit([1, 2], [1, 2]) == 0.0
    assert B.normalized_edit([1, 2, 3, 4], [9]) == 1.0
    assert B.jaccard_distance([1, 2, 2], [2, 3]) == pytest.approx(1 - 1 / 3)


def test_prompt_scores_identity():
    s = B.prompt_scores([1.0, 2.0, 3.0], n_bytes=6)
    assert s["per_token_ppl"] == pytest.approx(2.718281828 ** 2)
    assert s["bits_per_byte"] == pytest.approx(6.0 / 0.693147180 / 6)
