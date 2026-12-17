#!/usr/bin/env bash
# check_env.sh: verifies the environment needed to run the pipeline
ok()   { printf "  OK      %s\n" "$1"; }
miss() { printf "  MISSING %s\n" "$1"; }
has()  { command -v "$1" >/dev/null 2>&1; }

echo "== Tools =="
has git    && ok "git $(git --version | awk '{print $3}')" || miss "git"
has python && ok "python $(python --version 2>&1 | awk '{print $2}')" || miss "python"

echo "== Python version =="
python -c 'import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)' \
  && ok "python >= 3.11" || miss "python >= 3.11"

echo "== Python packages =="
for p in requests pandas pyarrow yaml scipy statsmodels cliffs_delta scikit_posthocs matplotlib seaborn tqdm pytest; do
  python -c "import $p" 2>/dev/null && ok "$p" || miss "$p"
done
python -m ruff --version >/dev/null 2>&1 && ok "ruff" || miss "ruff"

echo "== Network =="
code=$(curl -s -o /dev/null -w "%{http_code}" "https://review.opendev.org/changes/?n=1")
[ "$code" = "200" ] && ok "review.opendev.org reachable (HTTP $code)" || miss "review.opendev.org (HTTP $code)"

echo "== Disk =="
df -h . | awk 'NR==2{print "  INFO    free space: " $4}'
