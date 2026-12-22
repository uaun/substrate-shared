# Substrate Shared

The public front door of Substrate, a family of frameworks for continuity, memory and trust around AI minds and the people they work with. This repository holds the files the whole family shares in public.

- [llms.txt](llms.txt): what the family is, what is public now and what is not yet. Start here, or hand it to an agent.
- [jetsam/](jetsam/README.md): the public log of Substrate Jetsam, the opt-in channel by which operators send anonymized signals back to the family. Anyone can recount it. No packets have arrived yet.
- [SUBSTRATE.md](SUBSTRATE.md): the ruleset this repository inherits from the family.

No part of the family is open to contributors yet. When one opens, `llms.txt` will say so and link to its guide.

## Check it yourself

```
git clone https://github.com/uaun/substrate-shared
cd substrate-shared
bash tools/check.sh
```

It needs git, Python 3 and pytest. One step reads a list from a private repository of the family; without access it says `UNREACHABLE` and the rest still runs.

## License

Apache License 2.0. See [LICENSE](LICENSE).
