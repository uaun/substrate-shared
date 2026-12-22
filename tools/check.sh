#!/usr/bin/env bash
# tools/check.sh: this repository's one check, green before every merge.
#   the creation log: one JSON object per line, each branch created once
#   .gitignore: present, with the never-store mirror, and no tracked file on it
#   llms.txt: no unfilled placeholder
#   jetsam/: its own check
set -u
cd "$(dirname "$0")/.."
rc=0
python3 -I - <<'PY' || rc=1
import json, re, subprocess, sys
bad = []
seen = set()
for n, line in enumerate(open("ops/branches.jsonl", encoding="utf-8"), 1):
    if not line.strip():
        continue
    try:
        rec = json.loads(line)
    except json.JSONDecodeError as e:
        bad.append(f"ops/branches.jsonl:{n} is not JSON ({e})"); continue
    for k in ("event", "branch", "by", "at"):
        if not rec.get(k):
            bad.append(f"ops/branches.jsonl:{n} has no {k}")
    if rec.get("event") == "created":
        if rec.get("branch") in seen:
            bad.append(f"ops/branches.jsonl:{n} creates {rec['branch']} twice")
        seen.add(rec.get("branch"))
try:
    ignore = open(".gitignore", encoding="utf-8").read()
except FileNotFoundError:
    ignore = ""
if not re.search(r"never-store mirror: begin\n(?:\*\*/.+\n)+# never-store mirror: end", ignore):
    bad.append(".gitignore: the never-store mirror is missing or empty")
listed = subprocess.run(["git", "ls-files", "-ci", "--exclude-standard"], capture_output=True, text=True)
if listed.returncode:
    bad.append("git ls-files could not run, so tracked files were not read against .gitignore")
bad += [f"tracked but on the ignore list: {p}" for p in listed.stdout.splitlines()]
for n, line in enumerate(open("llms.txt", encoding="utf-8"), 1):
    if re.search(r"<[^>]*>", line):
        bad.append(f"llms.txt:{n} holds an unfilled placeholder")
for b in bad:
    print("FAIL:", b)
print(f"root: {len(seen)} branch(es) logged, {'RED' if bad else 'green'}")
sys.exit(1 if bad else 0)
PY
bash jetsam/tools/check.sh || rc=1
if [ $rc -eq 0 ]; then echo "check: GREEN"; else echo "check: RED"; fi
exit $rc
