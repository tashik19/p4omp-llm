# scripts/benchmark_all.py

import csv
from pathlib import Path

from config import (
    BENCHMARKS,
    SEQ_ROOT,
    GT_ROOT,
    LLM_ROOT,
    RESULTS_ROOT,
    THREADS,
    REPEATS,
)
from scripts.utils import compile_c, run_executable


def benchmark_variant(
    bench: str,
    variant_name: str,
    src: Path,
    use_openmp: bool,
    threads: int,
) -> dict:
    exe = src.with_suffix(".out")

    ok_c, log_c = compile_c(src, exe, use_openmp=use_openmp)
    if not ok_c:
        return {
            "benchmark": bench,
            "variant": variant_name,
            "threads": threads,
            "ok": False,
            "time": None,
            "speedup": None,
            "log": f"[compile error]\n{log_c}",
        }

    env_threads = []
    if use_openmp:
        env_threads = [str(threads)]

    ok_r, t_mean, log_r = run_executable(exe, args=[], repeats=REPEATS)
    return {
        "benchmark": bench,
        "variant": variant_name,
        "threads": threads,
        "ok": ok_r,
        "time": t_mean if ok_r else None,
        "speedup": None,  # filled later when we know seq time
        "log": log_r,
    }


def main():
    rows = []

    for bench in BENCHMARKS:
        # sequential
        seq_src = SEQ_ROOT / f"{bench}_seq.c"
        if not seq_src.exists():
            print(f"[WARN] Missing sequential for {bench}: {seq_src}")
            continue

        res_seq = benchmark_variant(bench, "seq", seq_src, use_openmp=False, threads=1)
        rows.append(res_seq)

        if not res_seq["ok"]:
            print(f"[WARN] seq failed for {bench}")
            continue

        t_seq = res_seq["time"]

        # GT OpenMP
        gt_src = GT_ROOT / f"{bench}_gt_nocomments.c"
        if gt_src.exists():
            res_gt = benchmark_variant(
                bench, "gt", gt_src, use_openmp=True, threads=THREADS
            )
            if res_gt["ok"] and t_seq and t_seq > 0:
                res_gt["speedup"] = t_seq / res_gt["time"]
            rows.append(res_gt)
        else:
            print(f"[WARN] missing GT for {bench}: {gt_src}")

        # LLM-generated versions (any file matching pattern)
        for llm_src in LLM_ROOT.glob(f"{bench}_*.c"):
            variant_name = f"llm_{llm_src.stem.split('_', 1)[1]}"
            res_llm = benchmark_variant(
                bench, variant_name, llm_src, use_openmp=True, threads=THREADS
            )
            if res_llm["ok"] and t_seq and t_seq > 0:
                res_llm["speedup"] = t_seq / res_llm["time"]
            rows.append(res_llm)

    # Write CSV
    out_csv = RESULTS_ROOT / "benchmark_results.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["benchmark", "variant", "threads", "ok", "time", "speedup", "log"]
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"[OK] wrote {out_csv}")


if __name__ == "__main__":
    main()
