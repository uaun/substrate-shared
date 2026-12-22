# ops

Append-only logs for this repository. Add lines; never rewrite, reorder or delete one.

- `branches.jsonl`: the creation log, in the family's shared line format (`event`, `branch`, `by`, `session`, `at`, `base`). One `created` line per branch a Claude session makes here, so a pruning tool can tell those branches from the operator's. A branch absent from this log is never pruned.

`tools/check.sh` is the repository's one check: this log, the never-store list in `.gitignore`, `llms.txt`, and then `jetsam/tools/check.sh`.
