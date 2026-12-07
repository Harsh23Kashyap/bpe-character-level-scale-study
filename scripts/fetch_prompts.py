"""Fetch arXiv abstracts (CC0 metadata) and build first-five-sentence prompts.

Rule: for each category, the arXiv API query below sorted by submission date ascending; an abstract with
fewer than 3 sentences is skipped; the first 5 kept per category form the development slice and the rest
are evaluation candidates, taken in order.
"""
import json
import os
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATEGORIES = ["cs.CL", "math.PR", "astro-ph.GA", "q-bio.NC", "econ.EM", "cond-mat.mtrl-sci"]
WINDOW = "[202403010000 TO 202403312359]"
PER_CATEGORY = 60
DEV_PER_CATEGORY = 5
ATOM = "{http://www.w3.org/2005/Atom}"
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\[])")


def first_sentences(text, k=5):
    text = re.sub(r"\s+", " ", text).strip()
    parts = SENTENCE_END.split(text)
    return parts, " ".join(parts[:k])


def query_url(cat):
    q = urllib.parse.quote(f"cat:{cat} AND submittedDate:{WINDOW}")
    return (f"http://export.arxiv.org/api/query?search_query={q}&sortBy=submittedDate&sortOrder=ascending"
            f"&start=0&max_results={PER_CATEGORY}")


def main():
    raw_dir = os.path.join(PKG, "data", "raw")
    out_path = os.path.join(PKG, "data", "prompts.jsonl")
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {out_path}")
    os.makedirs(raw_dir, exist_ok=True)
    rows = []
    for cat in CATEGORIES:
        raw_path = os.path.join(raw_dir, f"{cat}.xml")
        if not os.path.exists(raw_path):
            with urllib.request.urlopen(query_url(cat), timeout=60) as r, open(raw_path, "xb") as f:
                f.write(r.read())
            time.sleep(3.5)
        root = ET.parse(raw_path).getroot()
        kept = 0
        for entry in root.findall(f"{ATOM}entry"):
            arxiv_id = entry.find(f"{ATOM}id").text.rsplit("/", 1)[-1]
            parts, prompt = first_sentences(entry.find(f"{ATOM}summary").text)
            if len(parts) < 3:
                continue
            split = "dev" if kept < DEV_PER_CATEGORY else "eval"
            rows.append({"arxiv_id": arxiv_id, "category": cat, "order": kept, "split": split,
                         "n_sentences_used": min(5, len(parts)), "prompt": prompt})
            kept += 1
    with open(out_path, "x") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    counts = {}
    for row in rows:
        counts[(row["category"], row["split"])] = counts.get((row["category"], row["split"]), 0) + 1
    print(json.dumps({f"{c}/{s}": n for (c, s), n in sorted(counts.items())}, indent=1))


if __name__ == "__main__":
    import urllib.parse
    main()
