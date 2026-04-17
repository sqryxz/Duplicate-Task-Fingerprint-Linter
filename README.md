# Duplicate-Task Fingerprint Linter

Detects duplicate-adjacent task descriptions by computing deterministic similarity fingerprints.

## Overview

This CLI tool analyzes sequences of tasks and identifies pairs that may represent duplicated work based on text similarity. It uses a weighted combination of:

- **Jaccard similarity** (40% weight) - token set overlap
- **N-gram overlap** (30% weight) - character trigram similarity
- **Phrase overlap** (30% weight) - consecutive word pair similarity

## Installation

No external dependencies required. Uses Python standard library only.

```bash
# Clone or copy the project
cd duplicate_task_linter

# Verify Python 3 is available
python3 --version
```

## Usage

```bash
# Basic usage with input file
python linter.py --input fixtures/sample_tasks.json

# With output file
python linter.py --input fixtures/sample_tasks.json --output reports/sample_report.json

# Or with short flags
python linter.py -i fixtures/sample_tasks.json -o reports/sample_report.json
```

## Input Format

The input JSON file should contain a `tasks` array:

```json
{
  "tasks": [
    {
      "id": "TASK-001",
      "description": "Deploy containerized API service to staging environment"
    }
  ]
}
```

## Output Format

The linter outputs a JSON report:

```json
{
  "metadata": {
    "task_count": 12,
    "pairs_analyzed": 11
  },
  "flagged_pairs": [
    {
      "task_a_id": "TASK-001",
      "task_b_id": "TASK-002",
      "duplicate_score": 0.72,
      "shared_terms": ["api", "containerized", "deploy"],
      "overlap_reasons": ["high_jaccard", "shared_ngrams"],
      "recommended_action": "review"
    }
  ]
}
```

## Action Thresholds

| Score Range | Action  | Description                                    |
|-------------|---------|------------------------------------------------|
| >= 0.75     | `block` | Strong duplication suspected - block or merge   |
| >= 0.45     | `review`| Moderate similarity - requires human review    |
| < 0.45      | `allow` | Normal variation - proceed as normal           |

## Algorithm Details

### Text Normalization
1. Convert to lowercase
2. Remove punctuation
3. Tokenize on whitespace
4. Remove common stopwords and single characters

### Fingerprinting

**Jaccard Similarity**: `|A ∩ B| / |A ∪ B|` on normalized token sets

**N-gram Overlap**: Character trigrams (e.g., "api" → {"api"}) with overlap ratio

**Phrase Overlap**: Consecutive word pairs (e.g., "deploy API" → {("deploy", "api")})

### Scoring Formula

```
duplicate_score = (jaccard × 0.4) + (ngram_overlap × 0.3) + (phrase_overlap × 0.3)
```

## Files

- `linter.py` - Main CLI script
- `fixtures/sample_tasks.json` - Example task input
- `reports/sample_report.json` - Example output report
- `requirements.txt` - Dependency list (empty - stdlib only)
