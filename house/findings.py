#!/usr/bin/env python3
"""house/findings.py: a defect that one of this repository's checks found names the change that introduced it
(AP-all-0004 A2).

house/findings.jsonl holds one finding a line. `sign` says how the defect shows in a commit: a pattern present in
a path, or a pattern absent from it, as `git grep -E` reads it. This check does not search for the commit; it
tests the one a finding names, so anyone can recount it with git alone:

  - `found_by`: the commit that brought the check. The defect shows in a parent of it, so it was there first.
  - `introduced_by`: a commit before that, where the defect shows, and in no parent of which it shows. Or
    `UNMEASURED: <why>`. A defect already there at the first commit is older than the history, and no commit is
    named for it.
  - `fixed_by`, once it is fixed: the defect no longer shows there.

  python3 -I -B house/findings.py [--root DIR]

Exit 0: every finding holds. Exit 1: one does not, or the history is cut short by a shallow clone.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

FILE = "house/findings.jsonl"
UNMEASURED = re.compile(r"UNMEASURED: \S.*")


def git(root, *args):
    p = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, errors="replace")
    return p.returncode, p.stdout.strip()


def shows(root, sign, commit):
    """Whether the defect shows in that commit."""
    (kind, at), = sign.items()
    code, _ = git(root, "grep", "-qE", "-e", at["pattern"], commit, "--", at["path"])
    if code not in (0, 1):
        raise ValueError(f"git grep could not read its sign at {commit[:7]}")
    return (code == 0) == (kind == "present")


def is_commit(root, value):
    return bool(re.fullmatch(r"[0-9a-f]{40}", str(value))) and git(root, "cat-file", "-e", f"{value}^{{commit}}")[0] == 0


def before(root, a, b):
    return git(root, "merge-base", "--is-ancestor", a, b)[0] == 0


def parents(root, commit):
    return git(root, "rev-list", "--parents", "-n", "1", commit)[1].split()[1:]


def faults(root, f):
    """What is wrong with one finding."""
    sign = f.get("sign")
    if not (isinstance(sign, dict) and len(sign) == 1 and set(sign) <= {"present", "absent"}
            and all(isinstance(v, dict) and v.get("pattern") and v.get("path") for v in sign.values())):
        return ["its sign is not one pattern and path, present or absent"]
    if not f.get("what") or not f.get("at"):
        return ["it does not say what was found, or when"]
    found, made, fixed = f.get("found_by"), str(f.get("introduced_by") or ""), f.get("fixed_by")
    if not is_commit(root, found) or not before(root, found, "HEAD"):
        return ["found_by is not a full commit in this history"]
    bad = []
    if not any(shows(root, sign, p) for p in parents(root, found)):
        bad.append("the defect does not show before found_by, so the check did not find it there")
    if made.startswith("UNMEASURED"):
        if not UNMEASURED.fullmatch(made):
            bad.append("introduced_by is UNMEASURED and does not say why")
    elif not is_commit(root, made) or not before(root, made, found):
        bad.append("introduced_by is neither a full commit before found_by nor `UNMEASURED: <why>`")
    elif not shows(root, sign, made):
        bad.append(f"the defect does not show at {made[:7]}, the commit introduced_by names")
    elif not parents(root, made):
        bad.append(f"{made[:7]} is the first commit: the defect is older than the history, so introduced_by is UNMEASURED")
    elif any(shows(root, sign, p) for p in parents(root, made)):
        bad.append(f"the defect already shows before {made[:7]}, so that commit did not introduce it")
    if fixed is not None and (not is_commit(root, fixed) or not before(root, fixed, "HEAD") or shows(root, sign, fixed)):
        bad.append("fixed_by is not a commit in this history where the defect is gone")
    return bad


def check(root):
    """(exit code, lines to print)."""
    if git(root, "rev-parse", "--is-shallow-repository")[1] != "false":
        return 1, ["findings: this clone is shallow, so its history is cut short: git fetch --unshallow, then run again"]
    bad, ids, traced = [], set(), 0
    try:
        lines = open(os.path.join(root, FILE), encoding="utf-8").read().splitlines()
    except OSError:
        return 1, [f"findings: {FILE} could not be read"]
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            f = json.loads(line)
            if not isinstance(f, dict):
                raise ValueError("it is not an object")
            if not f.get("id") or f["id"] in ids:
                bad.append(f"line {n} repeats an id or has none")
            ids.add(f.get("id"))
            bad += [f"{f.get('id')}: {x}" for x in faults(root, f)]
            traced += not str(f.get("introduced_by")).startswith("UNMEASURED")
        except ValueError as e:
            bad.append(f"line {n}: {e}")
    out = [f"findings: FAIL: {x}" for x in bad]
    out.append(f"findings: {len(ids)} recorded, {traced} traced to a commit, {len(ids) - traced} UNMEASURED, "
               f"{'RED' if bad else 'green'}")
    return (1 if bad else 0), out


def main(argv):
    ap = argparse.ArgumentParser(description="A recorded defect names the change that introduced it.")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    code, lines = check(ap.parse_args(argv).root)
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
