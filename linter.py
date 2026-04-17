#!/usr/bin/env python3
"""
Duplicate-Task Fingerprint Linter

Detects duplicate-adjacent task descriptions by computing deterministic
similarity fingerprints.
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import List, Set, Tuple


STOPWORDS: Set[str] = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "as", "is", "was", "are", "were", "been",
    "be", "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "must", "shall", "can", "need",
    "that", "this", "these", "those", "it", "its", "they", "them",
    "their", "what", "which", "who", "whom", "whose", "when", "where",
    "why", "how", "all", "each", "every", "both", "few", "more", "most",
    "other", "some", "such", "no", "nor", "not", "only", "own", "same",
    "so", "than", "too", "very", "just", "also", "now", "here", "there",
}

PUNCTUATION_REGEX = re.compile(r"[^\w\s]")


def normalize_text(text: str) -> List[str]:
    """Lowercase, strip punctuation, tokenize on whitespace, remove stopwords."""
    text = text.lower()
    text = PUNCTUATION_REGEX.sub(" ", text)
    tokens = text.split()
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


def get_ngrams(text: str, n: int = 3) -> Set[str]:
    """Generate character n-grams from normalized text."""
    text = text.lower()
    text = PUNCTUATION_REGEX.sub("", text)
    text = text.replace(" ", "")
    if len(text) < n:
        return set()
    return set(text[i : i + n] for i in range(len(text) - n + 1))


def get_phrases(text: str) -> Set[Tuple[str, str]]:
    """Extract consecutive word pairs (phrases) from normalized text."""
    tokens = normalize_text(text)
    if len(tokens) < 2:
        return set()
    return set((tokens[i], tokens[i + 1]) for i in range(len(tokens) - 1))


def jaccard_similarity(set1: Set[str], set2: Set[str]) -> float:
    """Compute Jaccard similarity between two sets."""
    if not set1 or not set2:
        return 0.0
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    return intersection / union if union > 0 else 0.0


def ngram_overlap(set1: Set[str], set2: Set[str]) -> float:
    """Compute overlap ratio for n-gram sets."""
    if not set1 or not set2:
        return 0.0
    intersection = len(set1 & set2)
    smaller = min(len(set1), len(set2))
    return intersection / smaller if smaller > 0 else 0.0


def phrase_overlap(set1: Set[Tuple[str, str]], set2: Set[Tuple[str, str]]) -> float:
    """Compute overlap ratio for phrase sets."""
    if not set1 or not set2:
        return 0.0
    intersection = len(set1 & set2)
    smaller = min(len(set1), len(set2))
    return intersection / smaller if smaller > 0 else 0.0


def compute_duplicate_score(task_a: str, task_b: str) -> Tuple[float, List[str], List[str]]:
    """
    Compute duplicate score between two task descriptions.

    Returns:
        Tuple of (score, shared_terms, overlap_reasons)
    """
    tokens_a = set(normalize_text(task_a))
    tokens_b = set(normalize_text(task_b))

    ngrams_a = get_ngrams(task_a)
    ngrams_b = get_ngrams(task_b)

    phrases_a = get_phrases(task_a)
    phrases_b = get_phrases(task_b)

    jaccard = jaccard_similarity(tokens_a, tokens_b)
    ngram_sim = ngram_overlap(ngrams_a, ngrams_b)
    phrase_sim = phrase_overlap(phrases_a, phrases_b)

    score = (jaccard * 0.4) + (ngram_sim * 0.3) + (phrase_sim * 0.3)

    shared_terms = sorted(tokens_a & tokens_b)

    overlap_reasons = []
    if jaccard >= 0.3:
        overlap_reasons.append("high_jaccard")
    if ngram_sim >= 0.3:
        overlap_reasons.append("shared_ngrams")
    if phrase_sim >= 0.3:
        overlap_reasons.append("shared_phrases")

    return score, shared_terms, overlap_reasons


def get_action(score: float) -> str:
    """Determine recommended action based on score threshold."""
    if score >= 0.75:
        return "block"
    elif score >= 0.45:
        return "review"
    else:
        return "allow"


def analyze_tasks(tasks: List[dict]) -> dict:
    """
    Analyze all adjacent task pairs for duplication.

    Args:
        tasks: List of task dictionaries with 'id' and 'description' fields

    Returns:
        Analysis report dictionary
    """
    flagged_pairs = []

    for i in range(len(tasks) - 1):
        task_a = tasks[i]
        task_b = tasks[i + 1]

        score, shared_terms, overlap_reasons = compute_duplicate_score(
            task_a.get("description", ""), task_b.get("description", "")
        )

        action = get_action(score)

        pair_info = {
            "task_a": task_a.get("id", f"task_{i}") + ": " + task_a.get("description", "")[:80],
            "task_b": task_b.get("id", f"task_{i+1}") + ": " + task_b.get("description", "")[:80],
            "task_a_id": task_a.get("id", f"task_{i}"),
            "task_b_id": task_b.get("id", f"task_{i+1}"),
            "duplicate_score": round(score, 2),
            "shared_terms": shared_terms[:10],
            "overlap_reasons": overlap_reasons,
            "recommended_action": action,
        }

        flagged_pairs.append(pair_info)

    return {
        "metadata": {
            "task_count": len(tasks),
            "pairs_analyzed": len(tasks) - 1,
        },
        "flagged_pairs": flagged_pairs,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Duplicate-Task Fingerprint Linter"
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Input JSON file containing tasks"
    )
    parser.add_argument(
        "--output", "-o",
        help="Output JSON file for report (default: stdout)"
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: Input file '{args.input}' not found", file=sys.stderr)
        sys.exit(1)

    try:
        with open(input_path, "r") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in input file: {e}", file=sys.stderr)
        sys.exit(1)

    tasks = data.get("tasks", [])
    if not tasks:
        print("Error: No 'tasks' array found in input JSON", file=sys.stderr)
        sys.exit(1)

    report = analyze_tasks(tasks)

    output = json.dumps(report, indent=2)

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            f.write(output)
        print(f"Report written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
