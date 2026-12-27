#!/usr/bin/env bash
# tools/check.sh: this repository's one check, green before every merge.
#   the creation log: one JSON object per line, each branch created once
#   .gitignore: present, with the never-store mirror, and no tracked file on it
#   llms.txt: no unfilled placeholder
#   house/atlas-replies.jsonl: one JSON object per line, each id once, each kind one the atlas reads
#   .gitattributes: binaries to LFS, text never, and no byte changed under Jetsam's inbox and log
#   .github/workflows: every action pinned to a full commit, since the ingest writes to main
#   house/authors.py: no commit carries an address the family has banned (AP-all-0008), and its tests; where the
#     atlas cannot be read it says UNREACHABLE and checks nothing, which is not a clean reading
#   house/findings.py: a defect a check found names the change that introduced it (AP-all-0004), and its tests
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
KINDS = {"arrival", "blocked", "unreachable", "conflict", "question", "mismatch", "not-applicable", "reading"}
ids = set()
for n, line in enumerate(open("house/atlas-replies.jsonl", encoding="utf-8"), 1):
    if not line.strip():
        continue
    try:
        r = json.loads(line)
    except json.JSONDecodeError as e:
        bad.append(f"house/atlas-replies.jsonl:{n} is not JSON ({e})"); continue
    if r.get("id") in ids or not r.get("id"):
        bad.append(f"house/atlas-replies.jsonl:{n} repeats an id or has none ({r.get('id')})")
    ids.add(r.get("id"))
    if r.get("kind") not in KINDS:
        bad.append(f"house/atlas-replies.jsonl:{n} is of no kind the atlas reads ({r.get('kind')})")
    if r.get("kind") == "not-applicable" and not r.get("item"):
        bad.append(f"house/atlas-replies.jsonl:{n} is not-applicable and names no item")
def attrs(path):
    out = subprocess.run(["git", "check-attr", "filter", "text", "--", path], capture_output=True, text=True).stdout
    return tuple(l.rsplit(": ", 1)[1] for l in out.splitlines())
WANT = [(p, ("lfs", "unset")) for p in ("x.png", "x.wav", "x.mp4", "x.pdf", "x.zip", "x.glb")]
WANT += [(p, ("unspecified", "set")) for p in ("x.md", "x.json", "x.svg")]
WANT += [(p, ("unspecified", "unset")) for p in ("jetsam/inbox/x.json", "jetsam/inbox/refused/x.json",
                                                 "jetsam/log/soul/2026-11/x.json", "jetsam/inbox/x.png")]
for p, w in WANT:
    if attrs(p) != w:
        bad.append(f".gitattributes: {p} reads filter and text as {attrs(p)}, not {w}")
flows = subprocess.run(["git", "ls-files", ".github/workflows"], capture_output=True, text=True).stdout.splitlines()
for f in flows:
    for n, line in enumerate(open(f, encoding="utf-8"), 1):
        m = re.match(r"\s*(?:-\s*)?uses:\s*(\S+)", line)
        if m and not re.search(r"@[0-9a-f]{40}$", m[1]) and not m[1].startswith("./"):
            bad.append(f"{f}:{n} uses {m[1]}, which is not pinned to a commit")
for b in bad:
    print("FAIL:", b)
print(f"root: {len(seen)} branch(es) logged, {len(ids)} replies, {'RED' if bad else 'green'}")
sys.exit(1 if bad else 0)
PY
python3 -I -B house/authors.py || rc=1
python3 -I -B house/findings.py || rc=1
if python3 -c "import pytest" 2>/dev/null; then
  python3 -m pytest -q -p no:cacheprovider house/tests || rc=1
else
  echo "NOT RUN: pytest is not installed"; rc=1
fi
bash jetsam/tools/check.sh || rc=1
if [ $rc -eq 0 ]; then echo "check: GREEN"; else echo "check: RED"; fi
exit $rc
