# scripts/eval_pragmas.py

import csv
from pathlib import Path

from config import BENCHMARKS, GT_ROOT, LLM_ROOT, RESULTS_ROOT
from scripts.utils import read_text, extract_openmp_pragmas_with_context


def jaccard(a, b):
    if not a and not b:
        return 1.0
    sa, sb = set(a), set(b)
    inter = len(sa & sb)
    union = len(sa | sb)
    return inter / union if union > 0 else 0.0


def compare_pragmas(gt_src: str, llm_src: str):
    gt_pragmas = extract_openmp_pragmas_with_context(gt_src)
    llm_pragmas = extract_openmp_pragmas_with_context(llm_src)

    gt_list = [p["pragma"] for p in gt_pragmas]
    llm_list = [p["pragma"] for p in llm_pragmas]

    # Simple counts
    n_gt = len(gt_list)
    n_llm = len(llm_list)

    # Exact matches (by text)
    matches = set(gt_list) & set(llm_list)
    n_match = len(matches)

    precision = n_match / n_llm if n_llm > 0 else 0.0
    recall = n_match / n_gt if n_gt > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    # Jaccard on pragma strings
    jacc = jaccard(gt_list, llm_list)

    # Placement: count how many gt pragmas have a pragma in llm attached to same next_non_empty_line
    gt_map = {}
    for p in gt_pragmas:
        key = p["next_non_empty_line"]
        if key is not None:
            gt_map.setdefault(key, []).append(p["pragma"])

    llm_map = {}
    for p in llm_pragmas:
        key = p["next_non_empty_line"]
        if key is not None:
            llm_map.setdefault(key, []).append(p["pragma"])

    correct_placement = 0
    total_places = len(gt_map)

    for line, gt_list_line in gt_map.items():
        llm_list_line = llm_map.get(line, [])
        if not llm_list_line:
            continue
        # If there is at least one pragma overlap for this loop, count as correct placement
        if set(gt_list_line) & set(llm_list_line):
            correct_placement += 1

    placement_accuracy = (
        correct_placement / total_places if total_places > 0 else 0.0
    )

    return {
        "n_gt": n_gt,
        "n_llm": n_llm,
        "n_match": n_match,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "jaccard": jacc,
        "placement_accuracy": placement_accuracy,
    }


def main():
    rows = []

    for bench in BENCHMARKS:
        gt_path = GT_ROOT / f"{bench}_gt_nocomments.c"
        if not gt_path.exists():
            print(f"[WARN] missing GT for {bench}: {gt_path}")
            continue

        gt_src = read_text(gt_path)

        for llm_src in LLM_ROOT.glob(f"{bench}_*.c"):
            llm_text = read_text(llm_src)
            metrics = compare_pragmas(gt_src, llm_text)
            row = {
                "benchmark": bench,
                "llm_file": llm_src.name,
                **metrics,
            }
            rows.append(row)

    out_csv = RESULTS_ROOT / "pragma_eval.csv"
    out_csv.parent.mkdir(parents=True, exist_ok=True)

    with out_csv.open("w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "benchmark",
            "llm_file",
            "n_gt",
            "n_llm",
            "n_match",
            "precision",
            "recall",
            "f1",
            "jaccard",
            "placement_accuracy",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"[OK] wrote {out_csv}")


if __name__ == "__main__":
    main()
