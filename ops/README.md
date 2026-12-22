# ops

Append-only logs for this repository. Add lines; never rewrite, reorder or delete one.

- `branches.jsonl`: the creation log, in the family's shared line format (`event`, `branch`, `by`, `session`, `at`, `base`). One `created` line per branch a Claude session makes here, so a pruning tool can tell those branches from the operator's. A branch absent from this log is never pruned.

`house/atlas-replies.jsonl`, beside this folder, holds the house's answers to the family atlas's requests, one per line, by the same rule.

`tools/check.sh` is the repository's one check: these logs, the never-store list in `.gitignore`, the file rules in `.gitattributes`, `llms.txt`, the banned-address check (`house/authors.py`), and then `jetsam/tools/check.sh`.
