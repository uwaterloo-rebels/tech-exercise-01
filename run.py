"""Run the whole offline pipeline with one command.

Stages, in order:
  clean   data/raw -> data/processed/*.parquet, data/discussions.json.gz, stats/clean_quality.json
  rq1     data/processed -> stats/rq1.json and the RQ1 figures
  rq2     data/processed -> stats/rq2.json, stats/rq2_summary.json and the RQ2 figures
  cases   data/processed -> the six RQ3 cases, written to a temporary folder and compared
          with report/cases/selected.json. The files under report/cases/ are not touched,
          because their coding blocks were filled by hand.

Usage:
  python run.py --from raw         runs all four stages (needs data/raw/)
  python run.py --from processed   skips clean and runs rq1, rq2 and cases
  python run.py --from raw --no-cases   same as above without the cases check
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SELECTED = ROOT / "report" / "cases" / "selected.json"


def run_stage(name: str, cmd: list[str]) -> None:
    """Run one stage as a subprocess from the repository root and stop on the first error."""
    print(f"==> {name}: {' '.join(cmd[1:])}", flush=True)
    start = time.time()
    result = subprocess.run(cmd, cwd=ROOT)
    elapsed = time.time() - start
    if result.returncode != 0:
        print(f"==> {name} failed with exit code {result.returncode} after {elapsed:.0f}s", flush=True)
        sys.exit(result.returncode)
    print(f"==> {name} done in {elapsed:.0f}s", flush=True)


def check_cases(python: str) -> None:
    """Regenerate the case selection in a temporary folder and compare it with the committed one."""
    tmp = Path(tempfile.mkdtemp(prefix="cases_check_"))
    try:
        run_stage("cases", [python, "-m", "src.sample_cases", "--out-dir", str(tmp)])
        if not SELECTED.exists():
            print(f"==> cases: {SELECTED} is missing, nothing to compare", flush=True)
            return
        committed = json.loads(SELECTED.read_text(encoding="utf-8"))
        generated = json.loads((tmp / "selected.json").read_text(encoding="utf-8"))
        if committed == generated:
            numbers = [entry["change_number"] for entry in generated]
            print(f"==> cases: selection reproduced, same six changes {numbers}", flush=True)
        else:
            print("==> cases: the regenerated selection differs from report/cases/selected.json", flush=True)
            sys.exit(1)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the offline pipeline end to end.")
    parser.add_argument("--from", dest="start", choices=("raw", "processed"), required=True,
                        help="raw runs the clean stage first, processed skips it")
    parser.add_argument("--no-cases", action="store_true", help="skip the RQ3 selection check")
    args = parser.parse_args(argv)

    python = sys.executable
    total = time.time()

    if args.start == "raw":
        raw = Path(ROOT / "data" / "raw")
        if not raw.exists():
            print(f"data/raw not found at {raw}. Unpack raw.zip from the release there, or use --from processed.")
            return 2
        run_stage("clean", [python, "-m", "src.clean"])

    run_stage("rq1", [python, "-m", "src.analyze", "--rq", "1"])
    run_stage("rq2", [python, "-m", "src.analyze", "--rq", "2"])

    if not args.no_cases:
        check_cases(python)

    print(f"==> all stages done in {time.time() - total:.0f}s", flush=True)
    print("    numbers: data/processed/stats/*.json")
    print("    figures: figures/*.pdf")
    print("    cases:   report/cases/ (hand coded, not rewritten by this script)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
