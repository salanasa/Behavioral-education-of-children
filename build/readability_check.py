#!/usr/bin/env python3
"""Measure a manuscript file against the style guide and page budget.

Usage: python3 build/readability_check.py manuscript/01-preliminary.md [words_per_page]
Reports: word count (body only, footnotes excluded), estimated pages,
average sentence length, and sentences longer than 25 words.
"""
import re
import sys

WORDS_PER_PAGE = 280
MAX_WORDS = 25


def main(path, wpp=WORDS_PER_PAGE):
    text = open(path, encoding="utf-8").read()
    # Separate footnote definitions from the body.
    body_lines, notes = [], []
    for line in text.splitlines():
        (notes if re.match(r"^\[\^[^\]]+\]:", line) else body_lines).append(line)
    body = "\n".join(l for l in body_lines if not l.startswith("|") and not l.startswith("#"))
    body = re.sub(r"\[\^[^\]]+\]", "", body)
    words = re.findall(r"[\w؀-ۿ]+", body)
    note_words = re.findall(r"[\w؀-ۿ]+", "\n".join(notes))
    sentences = [s.strip() for s in re.split(r"[.!؟?\n]+", body) if s.strip()]
    lens = [len(re.findall(r"[\w؀-ۿ]+", s)) for s in sentences]
    long = [(n, s) for n, s in zip(lens, sentences) if n > MAX_WORDS]
    total = len(words) + len(note_words) * 0.6  # footnotes are set smaller
    print(f"file: {path}")
    print(f"body words: {len(words)}  footnote words: {len(note_words)}")
    print(f"estimated pages: {total / wpp:.1f}")
    if lens:
        print(f"sentences: {len(lens)}  average length: {sum(lens) / len(lens):.1f} words")
    print(f"sentences over {MAX_WORDS} words: {len(long)}")
    for n, s in long[:20]:
        print(f"  ({n}) {s[:120]}…")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else WORDS_PER_PAGE)
