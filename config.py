# config.py

from pathlib import Path

# Root paths
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_ROOT = PROJECT_ROOT / "data" / "npb"

RAW_ROOT = DATA_ROOT / "raw"      # NPB3.0-omp-C (per-benchmark subfolders here)
SEQ_ROOT = DATA_ROOT / "seq"
GT_ROOT = DATA_ROOT / "gt"
INPUT_ROOT = DATA_ROOT / "input"
LLM_ROOT = DATA_ROOT / "llm"

RESULTS_ROOT = PROJECT_ROOT / "results"
RESULTS_ROOT.mkdir(parents=True, exist_ok=True)

# Benchmarks you want to work with (adjust to your subset)
BENCHMARKS = [
    "bt",
    "cg",
    "ep",
    "ft",
    "is",
    "lu",
    "mg",
    "sp",
]

# Compiler config
CC = "gcc"
CFLAGS_SEQ = ["-O3"]              # sequential
CFLAGS_OMP = ["-O3", "-fopenmp"]  # OpenMP
THREADS = 8                       # default threads for OpenMP runs
REPEATS = 3                       # runs per executable
TIMEOUT_SECONDS = 600             # per run

# Where NPB main C files live inside RAW_ROOT
# -> data/npb/raw/bt/bt.c, data/npb/raw/cg/cg.c, ...
RAW_PATTERN = "{bench}/{bench}.c"

# CodeBERT model name (you can change)
CODEBERT_MODEL = "microsoft/codebert-base"
