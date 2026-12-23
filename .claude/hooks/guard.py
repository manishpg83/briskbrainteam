#!/usr/bin/env python3
"""PreToolUse hook: stops agents skipping gates or leaving their role.

Exit 0 = no objection (normal permission prompts still apply). Exit 2 = blocked.
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agency"))
sys.dont_write_bytecode = True
import agency  # noqa: E402

DOC_WRITERS = {
    "business-analyst": "docs/requirements",
    "ui-designer": "docs/design",
    "solution-architect": "docs/architecture",
}
REPORTS = ".agency/reports"
HUMAN_ONLY = re.compile(r"agency\.py\W+(approve|unblock)\b")
RECORD = re.compile(r"agency\.py\W+(?:(verdict)\W+\w+\W+(qa|review)|(regression|submit))\b")
RECORDERS = {"qa": ["qa-engineer"], "regression": ["qa-engineer"],
             "review": ["code-reviewer"], "submit": agency.BUILDERS}
STATE_FILE = re.compile(r"\.agency[/\\]+(state|\.lock)|state\.json")
PRODUCTION = re.compile(r"production\.sh|--prod(uction)?\b|--force\b.*\bpush|\bpush\b.*(--force|\s-f\b)")
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|e2e|specs?)/|[._-](test|spec)\.\w+$|(^|/)test_[^/]+\.py$",
                       re.I)


def block(reason):
    print(f"Blocked by agency guard: {reason}", file=sys.stderr)
    sys.exit(2)


def check_launch(target):
    if target == "Explore":
        return
    if target == "business-analyst":
        agency.load()
        return
    state = agency.load()
    before = {"ui-designer": "requirements",
              "solution-architect": "design" if state["ui"] else "requirements"}
    known = [*before, *agency.BUILDERS, "qa-engineer", "code-reviewer"]
    if target not in known:
        block(f"{target or 'that agent'} is not part of the team")
    problem = agency.gate_problem(state, before.get(target, "architecture"))
    if problem:
        block(problem)
    tasks = state["tasks"].values()
    if target in ("frontend-developer", "backend-developer"):
        if not any(t["owner"] == target and t["status"] == "in_progress" for t in tasks):
            block(f"{target} has no started task")
    if target == "code-reviewer" and not any(t["status"] == "in_review" for t in tasks):
        block("nothing has been submitted for review")
    if target == "qa-engineer":
        all_done = tasks and all(t["status"] == "done" for t in tasks)
        if not all_done and not any(t["status"] == "in_review" for t in tasks):
            block("nothing has been submitted for testing")


def check_write(agent, raw):
    # Compare real locations, so ".." and symlinks cannot leave the allowed folder.
    full = Path(os.path.realpath(ROOT / raw))
    try:
        path = full.relative_to(os.path.realpath(ROOT)).as_posix()
    except ValueError:
        block("agents may only write inside the project")
    low = path.lower()
    if agent in ("qa-engineer", "code-reviewer") and agency.inside(low, REPORTS):
        return
    if low.split("/")[0] in (".agency", ".claude", ".git"):
        block(f"{path} is part of the control system; a human edits it")
    if agent in DOC_WRITERS:
        if not agency.inside(path, DOC_WRITERS[agent]):
            block(f"{agent} writes only in {DOC_WRITERS[agent]}/")
    elif agent in agency.BUILDERS:
        owned = [p for t in agency.load()["tasks"].values()
                 if t["owner"] == agent and t["status"] == "in_progress" for p in t["paths"]]
        if not any(agency.inside(path, p) for p in owned):
            block(f"{path} is not in a started task of {agent}. Allowed: {owned or 'nothing'}")
    elif agent == "qa-engineer":
        if low.startswith("docs/") or not TEST_FILE.search(path):
            block("qa-engineer writes only tests and reports; report the defect instead")
    else:
        block(f"{agent or 'this agent'} does not write project files; delegate it")


def check_command(agent, command):
    if HUMAN_ONLY.search(command):
        block("approve and unblock are for the human, in their own terminal")
    if STATE_FILE.search(command):
        block("project state changes only through agency.py commands")
    for m in RECORD.finditer(command):
        allowed = RECORDERS[m.group(2) or m.group(3)]
        if agent not in allowed:
            block(f"only {', '.join(allowed)} may record that")
    if PRODUCTION.search(command):
        if agent != "devops-engineer":
            block("only devops-engineer runs production commands")
        problem = agency.release_problem(agency.load())
        if problem:
            block(problem)


def main():
    event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    tool, data = event.get("tool_name", ""), event.get("tool_input", {})
    agent = event.get("agent_type", "")
    try:
        if tool in ("Agent", "Task"):
            check_launch(data.get("subagent_type", ""))
        elif tool in ("Write", "Edit", "NotebookEdit"):
            check_write(agent, data.get("file_path") or data.get("notebook_path") or "")
        elif tool in ("Bash", "PowerShell"):
            check_command(agent, data.get("command", ""))
    except agency.Refused as e:
        block(str(e))


if __name__ == "__main__":
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    try:
        main()
    except Exception as e:  # a broken guard must not become an open gate
        block(f"guard error: {e!r}")
