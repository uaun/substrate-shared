#!/usr/bin/env python3
"""house/authors.py: no commit here carries an address the family has banned (AP-all-0008, re-derived from the
atlas's tools/authors.py for a public house).

The atlas lists each banned address by fingerprint only: the SHA-256 of its lowercase form. This repository is
public, so it keeps no copy of the list (AT.765); the check reads the atlas's at its main each time.

  python3 -I -B house/authors.py [--atlas DIR] [--root DIR]

DIR is a checkout of the atlas, read at its origin/main, else HEAD. Without it, $ATLAS_DIR, else the GitHub API
through `gh`. It hashes the author and committer of every commit on origin/main and HEAD since the repository's
first, every address in those commits' messages, git's user.email, and every address in the staged changes, and
looks for a fingerprint written in a tracked file. It prints counts, never an address or a whole fingerprint.

Exit 0: clean, or UNREACHABLE (the list could not be read, so nothing was checked, and the line says so).
Exit 1: a match, a fingerprint kept here, a list it cannot parse, or a history cut short by a shallow clone.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys

ATLAS = "uaun/substrate-atlas"
LIST = "ops/banned-authors.yaml"
ADDRESS = re.compile(r"[A-Za-z0-9._%+'-]+@[A-Za-z0-9.-]+[A-Za-z0-9]")


def run(*cmd, cwd=None):
    """(ok, stdout); a missing program reads as a failure."""
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True)
    except OSError:
        return False, ""
    return p.returncode == 0, p.stdout.decode("utf-8", "replace")


def read_list(atlas):
    """(text, where it was read) or (None, why not)."""
    if atlas:
        for ref in ("origin/main", "HEAD"):
            ok, sha = run("git", "rev-parse", "--short", ref, cwd=atlas)
            if ok:
                ok, text = run("git", "show", f"{ref}:{LIST}", cwd=atlas)
                return (text, f"the atlas at {sha.strip()}") if ok else (None, f"no {LIST} at the atlas's {ref}")
        return None, "that directory is not a git checkout"
    ok, sha = run("gh", "api", f"repos/{ATLAS}/commits/main", "--jq", ".sha")
    sha = sha.strip()
    if ok and re.fullmatch(r"[0-9a-f]{40}", sha):
        ok, text = run("gh", "api", f"repos/{ATLAS}/contents/{LIST}?ref={sha}", "-H", "Accept: application/vnd.github.raw")
        if ok:
            return text, f"the atlas at {sha[:7]}"
    return None, "the atlas is private and this checkout has no access to it"


def fingerprint(address):
    return hashlib.sha256(address.strip().lower().encode()).hexdigest()


def check(root, atlas):
    """(exit code, lines to print)."""
    text, where = read_list(atlas)
    if text is None:
        return 0, [f"authors: UNREACHABLE, nothing checked: {where}"]
    banned = set(re.findall(r"^\s*-\s*\{?\s*sha256:\s*[\"']?([0-9a-f]{64})\b", text, re.M))
    if not banned:
        return 1, [f"authors: the list read from {where} holds no fingerprint this check can parse"]
    if run("git", "rev-parse", "--is-shallow-repository", cwd=root)[1].strip() != "false":
        return 1, ["authors: this clone is shallow, so its history is cut short: git fetch --unshallow, then run again"]
    refs = ["HEAD"] + [r for r in ("origin/main",) if run("git", "rev-parse", "-q", "--verify", r, cwd=root)[0]]
    ok, log = run("git", "log", "--format=%h%x09%ae%x09%ce", *refs, cwd=root)
    if not ok:
        return 1, ["authors: git log could not be read"]
    found, commits = [], log.splitlines()
    for line in commits:
        sha, author, committer = line.split("\t")
        found += [f"commit {sha}'s {who}" for who, a in (("author", author), ("committer", committer))
                  if fingerprint(a) in banned]
    for entry in run("git", "log", "--format=%h%x09%B%x00", *refs, cwd=root)[1].split("\0"):
        sha, _, message = entry.strip("\n").partition("\t")
        if any(fingerprint(a) in banned for a in set(ADDRESS.findall(message))):
            found.append(f"commit {sha}'s message")
    if fingerprint(run("git", "config", "user.email", cwd=root)[1]) in banned:
        found.append("git's user.email")
    staged = run("git", "diff", "--cached", "--no-ext-diff", "--text", cwd=root)[1]
    if any(fingerprint(a) in banned for a in set(ADDRESS.findall(staged))):
        found.append("the staged changes")
    for f in sorted(banned):
        hits = run("git", "grep", "-l", "-i", "-F", f, cwd=root)[1].split("\n")
        found += [f"the fingerprint {f[:8]} is written in {p}" for p in hits if p]
    lines = [f"authors: MATCH: {x}" for x in found]
    lines.append(f"authors: {len(banned)} fingerprint(s) from {where}, {len(commits)} commits read, {len(found)} banned")
    return (1 if found else 0), lines


def main(argv):
    ap = argparse.ArgumentParser(description="No commit here carries a banned address.")
    ap.add_argument("--atlas", default=os.environ.get("ATLAS_DIR"))
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    a = ap.parse_args(argv)
    code, lines = check(a.root, a.atlas)
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
