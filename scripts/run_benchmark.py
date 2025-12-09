# scripts/run_benchmark.py

import argparse
import json
from pathlib import Path

from config import REPEATS, THREADS
from scripts.utils import compile_c, run_executable


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("src", type=str, help="C source file to compile and run")
    parser.add_argument("--exe", type=str, default=None, help="Output executable name")
    parser.add_argument(
        "--openmp", action="store_true", help="Compile with OpenMP flags"
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=None,
        help="Number of threads for OpenMP run (via OMP_NUM_THREADS)",
    )
    parser.add_argument(
        "--repeats", type=int, default=REPEATS, help="Number of runs for averaging"
    )
    args = parser.parse_args()

    src = Path(args.src).resolve()
    exe = Path(args.exe).resolve() if args.exe else src.with_suffix("")

    success, comp_log = compile_c(src, exe, use_openmp=args.openmp)
    if not success:
        result = {
            "ok": False,
            "phase": "compile",
            "src": str(src),
            "exe": str(exe),
            "log": comp_log,
        }
        print(json.dumps(result, indent=2))
        return

    env = None
    if args.openmp:
        # Let user expose OMP_NUM_THREADS outside if they prefer
        import os

        env = os.environ.copy()
        env["OMP_NUM_THREADS"] = str(args.threads or THREADS)

    ok, t_mean, run_log = run_executable(exe, args=[], repeats=args.repeats)
    result = {
        "ok": ok,
        "phase": "run",
        "src": str(src),
        "exe": str(exe),
        "time": t_mean,
        "log": run_log,
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
