# AI software agency for Claude Code

Nine agents that take a project from brief to production. You approve four points; a script and a hook hold the agents to them.

## Set up

You need Claude Code, git and Python 3.9 or later. On Windows, install Git for Windows and work in Git Bash.

1. Copy everything in this folder, including the hidden `.claude` and `.agency` folders, into your project's git repository. If the project already has a `.claude/settings.json`, merge the two.
2. In the project folder run `bash .agency/setup.sh`, then commit.
3. Run `claude` in the project folder. The session opens as the project manager.

## Use

| You type | What happens |
|---|---|
| `/kickoff <client brief>` | Creates the project and starts the business analyst |
| `/next` | Continues until it needs you |
| `python3 .agency/agency.py status` | Shows gates and tasks |

Approve in your own terminal, not in the chat. On Windows use PowerShell and type `py` in place of `python3`:

```
python3 .agency/agency.py approve requirements
python3 .agency/agency.py approve design
python3 .agency/agency.py approve architecture
python3 .agency/agency.py approve release
```

## Flow

```
brief → Business Analyst → [you] → Designer → [you] → Architect → [you]
      → Frontend + Backend in parallel → QA + Code Review in parallel
           ↑______ either one fails ______|     3 failed rounds → you
      → staging → regression → [you] → production
```

## What is enforced

- No agent starts before the approvals it depends on.
- If an approved document changes, its approval lapses.
- Developers write only in the paths of their started tasks. Two active tasks cannot share a path.
- Only QA and the reviewer can record their own verdicts. Both must pass.
- A release approval covers one commit. Any later change voids it.

## What is not

The hook prevents mistakes and shortcuts. It is not a security boundary: an agent with shell access could write a file or reach a server in a way the hook does not recognize. So keep production credentials off the machine that runs the agents, or put them behind an approval in your CI provider.

Project state is kept in `.agency/state.json`, outside git, so one project runs on one machine. Back it up if it matters. To begin the next project or feature in the same repo, move that file away and run `/kickoff`.

## Change

- **An agent's behavior**: edit its file in `.claude/agents/`.
- **Cost**: set `model: sonnet` or `model: haiku` in an agent's file. All use your session's model by default.
- **Rework limit**: `MAX_ROUNDS` in `.agency/agency.py`.
