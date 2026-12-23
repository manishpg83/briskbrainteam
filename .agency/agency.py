#!/usr/bin/env python3
"""Project state machine for the AI agency. Standard library only.

The agents do the work; this script decides what is allowed to happen next.
Run `python3 .agency/agency.py status` at any time.
"""
import argparse
import contextlib
import hashlib
import json
import os
import posixpath
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / ".agency" / "state.json"
LOCK = ROOT / ".agency" / ".lock"
DOC_GATES = ["requirements", "design", "architecture"]
BUILDERS = ["frontend-developer", "backend-developer", "devops-engineer"]
CHECKS = ["qa", "review"]
ACTIVE = ("in_progress", "in_review", "blocked")
MAX_ROUNDS = 3


class Refused(Exception):
    """The requested step is not allowed in the current state."""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load():
    if not STATE.exists():
        raise Refused('no project yet. Run: python3 .agency/agency.py init "Project name"')
    return json.loads(STATE.read_text(encoding="utf-8"))


def save(state):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    os.replace(tmp, STATE)


@contextlib.contextmanager
def locked():
    """Agents run in parallel, so state changes take turns."""
    deadline = time.time() + 10
    while True:
        try:
            LOCK.mkdir()
            break
        except FileExistsError:
            if time.time() > deadline:
                raise Refused(f"state is locked. If nothing is running, delete {LOCK}")
            time.sleep(0.05)
    try:
        yield
    finally:
        LOCK.rmdir()


def log(state, event):
    state["log"].append({"at": now(), "event": event})


def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True,
                       encoding="utf-8", errors="replace")
    if r.returncode:
        raise Refused(f"git {args[0]} failed: {r.stderr.strip()}")
    return r.stdout.strip()


# ---------- gates ----------

def gates_for(state):
    return [g for g in DOC_GATES if g != "design" or state["ui"]]


def digest(gate):
    folder = ROOT / "docs" / gate
    files = sorted(p for p in folder.rglob("*") if p.is_file()) if folder.exists() else []
    if not any(p.suffix == ".md" for p in files):
        raise Refused(f"docs/{gate}/ has no .md document yet")
    if gate == "architecture" and not any(p.name.startswith("api-contract.") for p in files):
        raise Refused("docs/architecture/ needs an api-contract.* file")
    h = hashlib.sha256()
    for p in files:
        h.update(p.relative_to(folder).as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def gate_problem(state, gate):
    """None when the gate and every gate before it hold, otherwise the reason."""
    for g in gates_for(state):
        record = state["gates"].get(g)
        if not record:
            return f"{g} is not approved by a human yet"
        try:
            if digest(g) != record["digest"]:
                return f"{g} changed after approval and needs approving again"
        except Refused as e:
            return str(e)
        if g == gate:
            return None
    return None  # design gate on a project without UI


def candidate_problem(state):
    """Why the current commit cannot be offered for release, or None."""
    problem = gate_problem(state, "architecture")
    if problem:
        return problem
    if not state["tasks"]:
        return "there are no tasks"
    unfinished = [i for i, t in state["tasks"].items() if t["status"] != "done"]
    if unfinished:
        return "unfinished tasks: " + ", ".join(unfinished)
    if git("status", "--porcelain"):
        return "there are uncommitted changes"
    reg = state["regression"]
    if not reg or reg["commit"] != git("rev-parse", "HEAD"):
        return "QA has not run regression on the current commit"
    if reg["result"] != "pass":
        return "the last regression run failed"
    return None


def release_problem(state):
    problem = candidate_problem(state)
    if problem:
        return problem
    record = state["gates"].get("release")
    if not record:
        return "release is not approved by a human yet"
    if record["commit"] != git("rev-parse", "HEAD"):
        return "release approval was for a different commit"
    return None


# ---------- tasks ----------

def clean_path(raw):
    p = posixpath.normpath(raw.strip().replace("\\", "/"))
    if p in (".", "") or p.startswith(("/", "..")) or ":" in p:
        raise Refused(f"bad path {raw!r}: use a file or folder inside the repo")
    if p.split("/")[0].lower() in (".agency", ".claude", ".git", "docs"):
        raise Refused(f"{p} cannot belong to a build task")
    return p


def inside(path, folder):
    return path == folder or path.startswith(folder + "/")


def get_task(state, tid):
    if tid not in state["tasks"]:
        raise Refused(f"no task {tid}")
    return state["tasks"][tid]


def need(task, tid, *statuses):
    if task["status"] not in statuses:
        raise Refused(f"{tid} is {task['status']}, expected {' or '.join(statuses)}")


# ---------- commands ----------

def cmd_init(a):
    if STATE.exists():
        raise Refused("a project already exists here")
    git("rev-parse", "--git-dir")
    state = {"project": a.name, "ui": not a.no_ui, "gates": {}, "tasks": {},
             "regression": None, "log": []}
    for g in gates_for(state):
        (ROOT / "docs" / g).mkdir(parents=True, exist_ok=True)
    log(state, f"project created: {a.name}")
    save(state)
    print(f"Created {a.name}. Next: business-analyst writes docs/requirements/")


def cmd_approve(a):
    if not sys.stdin.isatty():
        raise Refused("approvals are typed by a person in their own terminal (on Windows use PowerShell, not Git Bash)")
    state = load()
    if a.gate == "release":
        problem = candidate_problem(state)
        if problem:
            raise Refused(problem)
        record = {"commit": git("rev-parse", "HEAD")}
        what = f"release of commit {record['commit'][:10]} to PRODUCTION"
    else:
        order = gates_for(state)
        if a.gate not in order:
            raise Refused(f"this project has no {a.gate} gate")
        i = order.index(a.gate)
        if i and gate_problem(state, order[i - 1]):
            raise Refused(gate_problem(state, order[i - 1]))
        record = {"digest": digest(a.gate)}
        what = f"everything in docs/{a.gate}/"
    print(f"You are approving {what}.")
    if input(f"Type '{a.gate}' to approve: ").strip() != a.gate:
        raise Refused("not approved")
    with locked():
        state = load()
        # What was shown is what gets approved, even if a file changed meanwhile.
        state["gates"][a.gate] = {**record, "at": now()}
        log(state, f"human approved {a.gate}")
        save(state)
    print(f"Approved: {a.gate}")


def cmd_check(a):
    state = load()
    problem = release_problem(state) if a.gate == "release" else gate_problem(state, a.gate)
    if problem:
        raise Refused(problem)
    print(f"{a.gate}: OK")


def cmd_add(a):
    with locked():
        state = load()
        problem = gate_problem(state, "architecture")
        if problem:
            raise Refused(problem)
        depends = [d.strip() for d in a.depends.split(",") if d.strip()]
        for d in depends:
            get_task(state, d)
        tid = f"T{len(state['tasks']) + 1}"
        state["tasks"][tid] = {
            "title": a.title, "owner": a.owner, "accept": a.accept, "depends": depends,
            "paths": [clean_path(p) for p in a.paths.split(",") if p.strip()],
            "status": "todo", "round": 1, "verdicts": {}, "history": []}
        if not state["tasks"][tid]["paths"]:
            raise Refused("a task needs at least one path")
        log(state, f"{tid} added for {a.owner}: {a.title}")
        save(state)
    print(tid)


def cmd_start(a):
    with locked():
        state = load()
        task = get_task(state, a.id)
        need(task, a.id, "todo")
        problem = gate_problem(state, "architecture")
        if problem:
            raise Refused(problem)
        waiting = [d for d in task["depends"] if state["tasks"][d]["status"] != "done"]
        if waiting:
            raise Refused(f"{a.id} waits for {', '.join(waiting)}")
        for oid, other in state["tasks"].items():
            if other["status"] in ACTIVE:
                for p in task["paths"]:
                    for q in other["paths"]:
                        if inside(p, q) or inside(q, p):
                            raise Refused(f"{p} is in use by {oid}; finish that first")
        task["status"] = "in_progress"
        log(state, f"{a.id} started")
        save(state)
    print(f"{a.id} started. Launch {task['owner']}.")


def cmd_submit(a):
    with locked():
        state = load()
        task = get_task(state, a.id)
        need(task, a.id, "in_progress")
        task["status"], task["verdicts"] = "in_review", {}
        log(state, f"{a.id} submitted, round {task['round']}: {a.notes}")
        save(state)
    print(f"{a.id} is ready for qa-engineer and code-reviewer.")


def cmd_verdict(a):
    with locked():
        state = load()
        task = get_task(state, a.id)
        need(task, a.id, "in_review")
        if a.check in task["verdicts"]:
            raise Refused(f"{a.check} already gave a verdict this round")
        task["verdicts"][a.check] = {"result": a.result, "notes": a.notes}
        log(state, f"{a.id} {a.check}: {a.result}")
        missing = [c for c in CHECKS if c not in task["verdicts"]]
        if missing:
            message = f"{a.id}: waiting for {', '.join(missing)}"
        else:
            task["history"].append({"round": task["round"], **task["verdicts"]})
            if all(v["result"] == "pass" for v in task["verdicts"].values()):
                task["status"] = "done"
                message = f"{a.id} is done. Commit it."
            elif task["round"] >= MAX_ROUNDS:
                task["status"] = "blocked"
                message = f"{a.id} failed {MAX_ROUNDS} rounds and is BLOCKED. Ask the human."
            else:
                task["round"] += 1
                task["status"] = "in_progress"
                message = f"{a.id} goes back to {task['owner']}, round {task['round']}."
            log(state, message)
        save(state)
    print(message)


def cmd_unblock(a):
    if not sys.stdin.isatty():
        raise Refused("unblocking is done by a person in their own terminal (on Windows use PowerShell, not Git Bash)")
    with locked():
        state = load()
        task = get_task(state, a.id)
        need(task, a.id, "blocked")
        task["status"], task["round"] = "in_progress", 1
        log(state, f"human unblocked {a.id}: {a.notes}")
        task["history"].append({"human": a.notes})
        save(state)
    print(f"{a.id} is back with {task['owner']}.")


def cmd_regression(a):
    with locked():
        state = load()
        if git("status", "--porcelain"):
            raise Refused("commit everything before regression")
        state["regression"] = {"result": a.result, "notes": a.notes,
                               "commit": git("rev-parse", "HEAD"), "at": now()}
        log(state, f"regression: {a.result}")
        save(state)
    print(f"Regression recorded: {a.result}")


def cmd_show(a):
    print(json.dumps(get_task(load(), a.id), indent=2))


def cmd_status(a):
    state = load()
    print(f"PROJECT  {state['project']}\n\nGATES")
    for g in gates_for(state):
        print(f"  {g:<13} {gate_problem(state, g) or 'approved'}")
    print(f"  {'release':<13} {release_problem(state) or 'approved'}\n\nTASKS")
    for i, t in state["tasks"].items():
        print(f"  {i:<4} {t['status']:<12} round {t['round']}  {t['owner']:<19} {t['title']}")
    if not state["tasks"]:
        print("  none yet")


def main():
    for stream in (sys.stdout, sys.stderr):  # Windows defaults to a legacy code page
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description="AI agency project state")
    s = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, help_, *args):
        c = s.add_parser(name, help=help_)
        for names, kw in args:
            c.add_argument(*names, **kw)
        c.set_defaults(fn=fn)

    tid = (["id"], {})
    notes = (["--notes"], {"required": True})
    result = (["result"], {"choices": ["pass", "fail"]})
    gate = (["gate"], {"choices": DOC_GATES + ["release"]})
    add("init", cmd_init, "create the project", (["name"], {}),
        (["--no-ui"], {"action": "store_true", "help": "skip the design gate"}))
    add("status", cmd_status, "show gates and tasks")
    add("show", cmd_show, "show one task with its review history", tid)
    add("approve", cmd_approve, "HUMAN ONLY: approve a gate", gate)
    add("check", cmd_check, "exit 0 only if the gate holds", gate)
    add("add", cmd_add, "add a task", (["title"], {}),
        (["--owner"], {"required": True, "choices": BUILDERS}),
        (["--paths"], {"required": True, "help": "comma-separated files or folders"}),
        (["--accept"], {"required": True, "help": "acceptance criteria IDs"}),
        (["--depends"], {"default": "", "help": "comma-separated task IDs"}))
    add("start", cmd_start, "start a task", tid)
    add("submit", cmd_submit, "developer hands over a task", tid, notes)
    add("verdict", cmd_verdict, "QA or review verdict", tid,
        (["check"], {"choices": CHECKS}), result, notes)
    add("unblock", cmd_unblock, "HUMAN ONLY: reopen a blocked task", tid, notes)
    add("regression", cmd_regression, "QA result for the current commit", result, notes)
    a = p.parse_args()
    try:
        a.fn(a)
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
