"""house/authors.py against made-up repositories and a made-up list: each guard is seen to fail."""
import hashlib
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "authors.py"
GOOD, BAD = "good@example.invalid", "Made.Up@example.invalid"
PRINT = hashlib.sha256(BAD.lower().encode()).hexdigest()


def git(root, *args, email=GOOD):
    subprocess.run(["git", "-c", "user.name=t", "-c", f"user.email={email}", "-c", "commit.gpgsign=false", *args],
                   cwd=root, check=True, capture_output=True)


def repo(path, files):
    path.mkdir()
    git(path, "init", "-q", "-b", "main")
    git(path, "config", "user.email", GOOD)
    for name, text in files.items():
        (path / name).parent.mkdir(parents=True, exist_ok=True)
        (path / name).write_text(text)
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", "first")
    return path


def atlas(tmp, text=None):
    return repo(tmp / "atlas", {"ops/banned-authors.yaml":
                                text or f"fingerprints:\n  - {{sha256: {PRINT}, ruling: T.1}}\n"})


def run(house, atlas_dir):
    p = subprocess.run([sys.executable, "-I", "-B", str(TOOL), "--root", str(house), "--atlas", str(atlas_dir)],
                       capture_output=True, text=True)
    out = p.stdout + p.stderr
    assert BAD.lower() not in out.lower() and PRINT not in out, "an address or a whole fingerprint was printed"
    return p.returncode, out


def test_a_clean_history_reads_clean(tmp_path):
    code, out = run(repo(tmp_path / "h", {"a": "x"}), atlas(tmp_path))
    assert code == 0 and "1 fingerprint(s)" in out and "1 commits read, 0 banned" in out


def test_a_banned_author_is_red_whatever_the_case(tmp_path):
    h = repo(tmp_path / "h", {"a": "x"})
    git(h, "commit", "-q", "--allow-empty", "-m", "second", email=BAD.upper())
    code, out = run(h, atlas(tmp_path))
    assert code == 1 and "'s author" in out and "'s committer" in out


def test_a_banned_address_in_a_commit_message_is_red(tmp_path):
    h = repo(tmp_path / "h", {"a": "x"})
    git(h, "commit", "-q", "--allow-empty", "-m", f"second\n\nCo-Authored-By: Someone <{BAD}>")
    code, out = run(h, atlas(tmp_path))
    assert code == 1 and "'s message" in out and "'s author" not in out


def test_a_banned_user_email_is_red(tmp_path):
    h = repo(tmp_path / "h", {"a": "x"})
    git(h, "config", "user.email", BAD)
    code, out = run(h, atlas(tmp_path))
    assert code == 1 and "user.email" in out


def test_a_banned_address_in_the_staged_changes_is_red(tmp_path):
    h = repo(tmp_path / "h", {"a": "x"})
    (h / "b").write_text(f"write to <{BAD}>.\n")
    git(h, "add", "b")
    code, out = run(h, atlas(tmp_path))
    assert code == 1 and "staged changes" in out


def test_a_fingerprint_kept_in_this_public_house_is_red(tmp_path):
    code, out = run(repo(tmp_path / "h", {"list.yaml": PRINT}), atlas(tmp_path))
    assert code == 1 and "is written in list.yaml" in out


def test_an_unreachable_atlas_is_said_and_never_a_clean_reading(tmp_path):
    (tmp_path / "none").mkdir()
    code, out = run(repo(tmp_path / "h", {"a": "x"}), tmp_path / "none")
    assert code == 0 and "UNREACHABLE, nothing checked" in out and "0 banned" not in out


def test_a_list_that_cannot_be_parsed_is_red(tmp_path):
    code, out = run(repo(tmp_path / "h", {"a": "x"}), atlas(tmp_path, "fingerprints: moved\n"))
    assert code == 1 and "holds no fingerprint" in out


def test_a_shallow_clone_is_red(tmp_path):
    h = repo(tmp_path / "h", {"a": "x"})
    git(h, "commit", "-q", "--allow-empty", "-m", "second")
    git(tmp_path, "clone", "-q", "--depth", "1", h.as_uri(), "s")
    code, out = run(tmp_path / "s", atlas(tmp_path))
    assert code == 1 and "shallow" in out
