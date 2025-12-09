# LLM OpenMP Pragma Evaluation (NPB3.0-omp-C)

This project evaluates LLMs on their ability to generate OpenMP pragmas for
the C-based NAS Parallel Benchmarks (NPB3.0-omp-C).

## Layout

- `config.py`: paths, compiler flags, benchmark list, CodeBERT model name.
- `scripts/utils.py`: shared helpers (comment stripping, compile/run, pragma extraction).
- `scripts/strip_comments_pragmas.py`: prepares `seq`, `gt`, and `input` variants.
- `scripts/run_benchmark.py`: compiles and runs a single C file, returns JSON.
- `scripts/benchmark_all.py`: runs all benchmarks for seq/GT/LLM and computes speedup.
- `scripts/llm_generate.py`: LLM pragma generation with iterative refinement.
- `scripts/eval_pragmas.py`: structural/lexical pragma comparison (GT vs LLM).
- `scripts/codebert_eval.py`: CodeBERT similarity (GT vs LLM).

## Basic workflow

1. Put your original NPB3.0-omp-C files under `data/npb/raw/` and adjust `RAW_PATTERN`
   in `config.py` to match their names.

2. Prepare dataset:
   ```bash
   python -m scripts.strip_comments_pragmas
