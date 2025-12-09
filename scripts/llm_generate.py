# scripts/llm_generate.py

import argparse
from pathlib import Path
from typing import Optional

from config import BENCHMARKS, INPUT_ROOT, LLM_ROOT
from scripts.utils import read_text, write_text, compile_c


# --------- YOU MUST IMPLEMENT THIS ---------
def call_llm(prompt: str, model_name: str = "your-llm") -> str:
    """
    Placeholder for actual LLM call.
    You should replace this with OpenAI, local LLM, or whatever you use.
    It must return full C code as a string.
    """
    raise NotImplementedError("Implement call_llm() with your LLM API.")


def build_system_prompt() -> str:
    return (
        "You are an expert C and OpenMP programmer. "
        "Your task is to insert OpenMP pragmas (#pragma omp ...) into the provided C code "
        "to parallelize it while preserving functional behavior. "
        "You must return COMPLETE compilable C code. You may not change the algorithm "
        "or reorder computations in a way that breaks the output.\n\n"
    )


def build_user_prompt_zero_shot(code: str) -> str:
    return (
        "Here is a C program with no OpenMP pragmas. "
        "Add appropriate OpenMP pragmas to parallelize the code. "
        "You must:\n"
        "- Keep the algorithm and data structures unchanged\n"
        "- Return full compilable C code\n"
        "- Prefer #pragma omp parallel for, reduction, private, shared clauses as needed\n\n"
        "CODE START\n"
        f"{code}\n"
        "CODE END\n"
    )


def iterative_generate_for_file(
    bench: str,
    strategy: str,
    max_iters: int = 3,
) -> Optional[Path]:
    input_path = INPUT_ROOT / f"{bench}_input.c"
    if not input_path.exists():
        print(f"[WARN] input not found for {bench}: {input_path}")
        return None

    src_input = read_text(input_path)
    system_prompt = build_system_prompt()
    user_prompt = build_user_prompt_zero_shot(src_input)

    prompt = system_prompt + user_prompt

    last_code = None
    last_log = None
    use_openmp = True

    for it in range(max_iters):
        print(f"[{bench}] LLM generation iter {it + 1}/{max_iters} ({strategy})")

        code = call_llm(prompt)
        last_code = code

        out_path = LLM_ROOT / f"{bench}_{strategy}_iter{it+1}.c"
        write_text(out_path, code)

        exe = out_path.with_suffix(".out")
        ok_c, log_c = compile_c(out_path, exe, use_openmp=use_openmp)

        if ok_c:
            print(f"[OK] compilation succeeded for {out_path}")
            # Optionally run here or leave to benchmark_all.py
            final_path = LLM_ROOT / f"{bench}_{strategy}.c"
            write_text(final_path, code)
            return final_path
        else:
            print(f"[WARN] compilation failed for {out_path}")
            last_log = log_c
            # refine prompt
            prompt = (
                system_prompt
                + "Your previous code failed to compile. "
                "Here is the compiler error. Fix your code accordingly.\n\n"
                "Compiler error:\n"
                f"{log_c}\n\n"
                "Here is your previous attempt; correct ONLY what is necessary "
                "to fix the compilation problems and retain OpenMP pragmas:\n\n"
                "CODE START\n"
                f"{code}\n"
                "CODE END\n"
            )

    print(f"[FAIL] Could not obtain compilable code for {bench} after {max_iters} iterations.")
    if last_log:
        print("Last compiler error:\n", last_log)
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--bench",
        type=str,
        default=None,
        help="Single benchmark to process. If omitted, all.",
    )
    parser.add_argument(
        "--strategy",
        type=str,
        default="zero_shot",
        help="Strategy name used in file naming (e.g., zero_shot, few_shot, rag).",
    )
    args = parser.parse_args()

    LLM_ROOT.mkdir(parents=True, exist_ok=True)

    if args.bench:
        benches = [args.bench]
    else:
        benches = BENCHMARKS

    for b in benches:
        iterative_generate_for_file(b, strategy=args.strategy)


if __name__ == "__main__":
    main()
