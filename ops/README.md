# ops

Append-only logs for this repository. Add lines; never rewrite, reorder or delete one.

- `branches.jsonl`: the creation log, in the family's shared line format (`event`, `branch`, `by`, `session`, `at`, `base`). One `created` line per branch a Claude session makes here, so a pruning tool can tell those branches from the operator's. A branch absent from this log is never pruned.

`house/atlas-replies.jsonl`, beside this folder, holds the house's answers to the family atlas's requests, one per line, by the same rule.

`house/findings.jsonl` holds the defects this repository's checks found that were already there, one per line; a line is never removed, and one still open changes once, to gain `fixed_by`. Each names the commit that introduced it, or says `UNMEASURED` and why: a defect as old as the first commit is never blamed on one. `house/findings.py` tests every entry against the history, and its header says what each field means.

When a new check turns red on something that was already here, find the commit that introduced it by bisecting the history, fix the defect, and add its line in the change that follows, since a line names the check's own commit.

`tools/check.sh` is the repository's one check: these logs, the never-store list in `.gitignore`, the file rules in `.gitattributes`, `llms.txt`, the banned-address check (`house/authors.py`), the findings (`house/findings.py`), and then `jetsam/tools/check.sh`.
