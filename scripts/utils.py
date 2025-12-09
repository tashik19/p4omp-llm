# scripts/utils.py

import re
import subprocess
import time
from pathlib import Path
from typing import List, Tuple, Dict, Optional

from config import CC, CFLAGS_SEQ, CFLAGS_OMP, TIMEOUT_SECONDS


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def remove_c_comments(source: str) -> str:
    """
    Remove // and /* */ comments from a C source.
    Not perfect but good enough for this project.
    """
    # Remove /* ... */
    pattern_block = re.compile(r"/\*.*?\*/", re.DOTALL)
    no_block = re.sub(pattern_block, "", source)

    # Remove // ... end of line
    pattern_line = re.compile(r"//.*?$", re.MULTILINE)
    no_line = re.sub(pattern_line, "", no_block)

    return no_line


def remove_openmp_pragmas(source: str) -> str:
    """
    Remove lines starting with #pragma omp.
    """
    out_lines = []
    for line in source.splitlines():
        stripped = line.lstrip()
        if stripped.lower().startswith("#pragma omp"):
            continue
        out_lines.append(line)
    return "\n".join(out_lines) + "\n"


def normalize_whitespace(s: str) -> str:
    return " ".join(s.split())


def compile_c(
    src: Path,
    exe: Path,
    use_openmp: bool = False,
    extra_flags: Optional[List[str]] = None,
) -> Tuple[bool, str]:
    flags = CFLAGS_OMP if use_openmp else CFLAGS_SEQ
    if extra_flags:
        flags = flags + extra_flags

    cmd = [CC] + flags + ["-o", str(exe), str(src)]
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=TIMEOUT_SECONDS,
        )
        success = proc.returncode == 0
        msg = proc.stdout + "\n" + proc.stderr
        return success, msg
    except subprocess.TimeoutExpired:
        return False, f"Compilation timeout after {TIMEOUT_SECONDS}s"


def run_executable(
    exe: Path,
    args: Optional[List[str]] = None,
    repeats: int = 3,
) -> Tuple[bool, float, str]:
    if args is None:
        args = []

    times = []
    logs = []

    for i in range(repeats):
        start = time.perf_counter()
        try:
            proc = subprocess.run(
                [str(exe)] + args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            return False, float("inf"), f"Run timeout after {TIMEOUT_SECONDS}s"

        end = time.perf_counter()
        dt = end - start
        times.append(dt)
        logs.append(proc.stdout + "\n" + proc.stderr)

        if proc.returncode != 0:
            return False, float("inf"), f"Non-zero exit code:\n{logs[-1]}"

    avg_time = sum(times) / len(times)
    return True, avg_time, "\n".join(logs)


def extract_openmp_pragmas_with_context(source: str) -> List[Dict]:
    """
    Extract #pragma omp lines and their following non-empty line index.
    Returns a list of dict:
    {
        "pragma": normalized pragma string,
        "line_no": original line number (1-based),
        "next_non_empty_line": index (1-based) of next non-empty line or None
    }
    """
    lines = source.splitlines()
    pragmas = []

    for idx, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.lower().startswith("#pragma omp"):
            pragma_raw = stripped
            # normalize: collapse whitespace and canonicalize
            pragma_norm = normalize_whitespace(pragma_raw)

            # find next non-empty line
            j = idx + 1
            next_line_no = None
            while j < len(lines):
                if lines[j].strip():
                    next_line_no = j + 1  # 1-based
                    break
                j += 1

            pragmas.append(
                {
                    "pragma": pragma_norm,
                    "line_no": idx + 1,
                    "next_non_empty_line": next_line_no,
                }
            )

    return pragmas
