# scripts/strip_comments_pragmas.py

import argparse
from pathlib import Path

from config import BENCHMARKS, RAW_ROOT, SEQ_ROOT, GT_ROOT, INPUT_ROOT, RAW_PATTERN
from scripts.utils import (
    read_text,
    write_text,
    remove_c_comments,
    remove_openmp_pragmas,
)


def prepare_benchmark(bench: str) -> None:
    raw_path = RAW_ROOT / RAW_PATTERN.format(bench=bench)
    if not raw_path.exists():
        raise FileNotFoundError(f"Raw file not found for {bench}: {raw_path}")

    src = read_text(raw_path)

    # ----- GT version (expert OpenMP) -----
    # v1: remove comments but KEEP pragmas
    gt_nocomments = remove_c_comments(src)
    gt_path = GT_ROOT / f"{bench}_gt_nocomments.c"
    write_text(gt_path, gt_nocomments)

    # ----- Sequential baseline -----
    # Remove pragmas, keep comments for now
    seq_src = remove_openmp_pragmas(src)
    seq_path = SEQ_ROOT / f"{bench}_seq.c"
    write_text(seq_path, seq_src)

    # ----- LLM input version -----
    # Start from sequential version, then remove comments and pragmas just in case
    seq_no_comments = remove_c_comments(seq_src)
    seq_no_comments_no_pragmas = remove_openmp_pragmas(seq_no_comments)
    input_path = INPUT_ROOT / f"{bench}_input.c"
    write_text(input_path, seq_no_comments_no_pragmas)

    print(f"[OK] Prepared benchmark '{bench}'")
    print(f"      GT:    {gt_path}")
    print(f"      SEQ:   {seq_path}")
    print(f"      INPUT: {input_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--bench",
        type=str,
        default=None,
        help="Single benchmark to process (e.g., 'bt'). If omitted, all BENCHMARKS.",
    )
    args = parser.parse_args()

    if args.bench:
        prepare_benchmark(args.bench)
    else:
        for b in BENCHMARKS:
            prepare_benchmark(b)


if __name__ == "__main__":
    main()
