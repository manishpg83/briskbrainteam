---
name: kickoff
description: Start a new project or feature from a client brief.
disable-model-invocation: true
---

Start this project:

$ARGUMENTS

1. If the brief above is empty or too thin to name the users and the main job they need done, ask for that first.
2. Check `python3 .agency/agency.py status`. If a project already exists, say so and ask what the human wants to do.
3. Otherwise run `python3 .agency/agency.py init "<short name>"`, with `--no-ui` if there is no user interface.
4. Launch `business-analyst` with the full brief word for word, then follow your order of work.
