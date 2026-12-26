"""house/findings.py against made-up repositories: each guard is seen to fail."""
import json
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "findings.py"
SIGN = {"present": {"pattern": "bad", "path": "a.txt"}}


def git(root, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                           *args], cwd=root, check=True, capture_output=True, text=True).stdout.strip()


def history(path, *texts):
    """A repository with one commit for each text of a.txt, and the commits' names."""
    path.mkdir()
    git(path, "init", "-q", "-b", "main")
    names = []
    for n, text in enumerate(texts):
        (path / "a.txt").write_text(text)
        (path / "n.txt").write_text(str(n))
        git(path, "add", "-A")
        git(path, "commit", "-q", "-m", f"c{n}")
        names.append(git(path, "rev-parse", "HEAD"))
    return path, names


def run(root, *findings):
    (root / "house").mkdir(exist_ok=True)
    (root / "house/findings.jsonl").write_text("".join(json.dumps(f) + "\n" for f in findings))
    p = subprocess.run([sys.executable, "-I", "-B", str(TOOL), "--root", str(root)], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def finding(found, made, **more):
    return {"id": "F-1", "at": "2026-12-26", "what": "a bad line", "sign": SIGN, "found_by": found,
            "introduced_by": made, **more}


def test_the_commit_that_introduced_it_is_accepted(tmp_path):
    root, c = history(tmp_path / "h", "ok", "bad", "bad", "ok")
    code, out = run(root, finding(c[3], c[1], fixed_by=c[3]))
    assert code == 0 and "1 recorded, 1 traced to a commit, 0 UNMEASURED, green" in out


def test_a_later_commit_that_only_carries_it_is_refused(tmp_path):
    root, c = history(tmp_path / "h", "ok", "bad", "bad", "ok")
    code, out = run(root, finding(c[3], c[2]))
    assert code == 1 and "already shows before" in out


def test_a_commit_without_the_defect_is_refused(tmp_path):
    root, c = history(tmp_path / "h", "ok", "ok", "bad", "ok")
    code, out = run(root, finding(c[3], c[1]))
    assert code == 1 and "does not show at" in out


def test_a_defect_older_than_the_history_names_no_commit(tmp_path):
    root, c = history(tmp_path / "h", "bad", "bad", "bad", "ok")
    code, out = run(root, finding(c[3], c[0]))
    assert code == 1 and "older than the history" in out
    code, out = run(root, finding(c[3], c[1]))
    assert code == 1 and "already shows before" in out
    code, out = run(root, finding(c[3], "UNMEASURED: the first commit already has it"))
    assert code == 0 and "1 UNMEASURED" in out


def test_no_commit_and_no_reason_is_refused(tmp_path):
    root, c = history(tmp_path / "h", "ok", "bad", "ok")
    for made in (None, "", "UNMEASURED", "UNMEASURED: ", "somebody", c[1][:7], "0" * 40):
        code, out = run(root, finding(c[2], made))
        assert code == 1 and "introduced_by" in out, made


def test_a_check_that_found_nothing_is_refused(tmp_path):
    root, c = history(tmp_path / "h", "ok", "bad", "ok", "ok")
    code, out = run(root, finding(c[3], c[1]))
    assert code == 1 and "does not show before found_by" in out


def test_fixed_by_is_where_the_defect_is_gone(tmp_path):
    root, c = history(tmp_path / "h", "ok", "bad", "bad", "ok")
    code, out = run(root, finding(c[2], c[1], fixed_by=c[2]))
    assert code == 1 and "fixed_by is not a commit" in out


def test_a_missing_line_is_a_sign_too(tmp_path):
    root, c = history(tmp_path / "h", "rule", "none", "rule")
    absent = {"absent": {"pattern": "rule", "path": "a.txt"}}
    code, out = run(root, finding(c[2], c[1], sign=absent))
    assert code == 0 and "1 traced" in out


def test_a_repeated_id_a_bad_sign_and_a_broken_line_are_red(tmp_path):
    root, c = history(tmp_path / "h", "ok", "bad", "ok")
    good = finding(c[2], c[1])
    assert "repeats an id" in run(root, good, good)[1]
    code, out = run(root, {**good, "sign": {"present": {"pattern": "bad"}}})
    assert code == 1 and "its sign is not" in out
    code, out = run(root, {**good, "sign": {"present": {"pattern": "(", "path": "a.txt"}}})
    assert code == 1 and "could not read its sign" in out
    (root / "house/findings.jsonl").write_text("not json\n")
    p = subprocess.run([sys.executable, "-I", "-B", str(TOOL), "--root", str(root)], capture_output=True, text=True)
    assert p.returncode == 1 and "line 1" in p.stdout


def test_a_shallow_clone_is_never_a_pass(tmp_path):
    root, c = history(tmp_path / "h", "ok", "bad", "ok")
    git(tmp_path, "clone", "-q", "--depth", "1", root.as_uri(), "s")
    code, out = run(tmp_path / "s", finding(c[2], c[1]))
    assert code == 1 and "shallow" in out
