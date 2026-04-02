"""GAIA answer normalization and scoring.

Implements the official GAIA benchmark scoring logic:
- Numeric answers: strip $, %, commas → float comparison
- List answers (comma/semicolon-separated): element-wise comparison
- String answers: lowercase, strip whitespace and punctuation → exact match
"""

from __future__ import annotations

import re
import string


def normalize_number_str(number_str: str) -> float:
    """Normalize a number string by removing currency/percent/commas."""
    cleaned = number_str.replace("$", "").replace("%", "").replace(",", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return float("inf")


def normalize_str(input_str: str, remove_punct: bool = True) -> str:
    """Normalize a string: lowercase, strip whitespace, optionally remove punctuation."""
    s = input_str.lower().strip()
    if remove_punct:
        s = s.translate(str.maketrans("", "", string.punctuation))
    # Collapse all whitespace
    s = re.sub(r"\s+", "", s)
    return s


def _is_float(s: str) -> bool:
    try:
        normalize_number_str(s)
        return normalize_number_str(s) != float("inf")
    except (ValueError, OverflowError):
        return False


def _split_list(s: str) -> list[str]:
    """Split an answer string by comma or semicolon."""
    return [item.strip() for item in re.split(r"[,;]", s) if item.strip()]


def question_scorer(model_answer: str, ground_truth: str) -> bool:
    """Score a model answer against the ground truth using GAIA's exact-match logic."""
    if not model_answer or not ground_truth:
        return False

    model_answer = model_answer.strip()
    ground_truth = ground_truth.strip()

    # Numeric comparison
    if _is_float(ground_truth):
        return normalize_number_str(model_answer) == normalize_number_str(ground_truth)

    # List comparison (ground truth contains comma or semicolon)
    if "," in ground_truth or ";" in ground_truth:
        gt_items = _split_list(ground_truth)
        model_items = _split_list(model_answer)

        if len(gt_items) != len(model_items):
            return False

        for gt_item, model_item in zip(gt_items, model_items):
            if _is_float(gt_item):
                if normalize_number_str(model_item) != normalize_number_str(gt_item):
                    return False
            else:
                if normalize_str(model_item) != normalize_str(gt_item):
                    return False
        return True

    # String comparison
    return normalize_str(model_answer) == normalize_str(ground_truth)
