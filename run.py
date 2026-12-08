"""Where should agent knowledge live? CLAUDE.md vs skill vs subagent vs prompt vs nothing.

Usage:
  python3 run.py --model sonnet --n 3            # every condition x task, 3 times
  python3 run.py --model haiku --n 1 --only skill --task no_migration
  python3 run.py --eval-only                     # re-score saved work dirs, no API calls

Each trial copies fixture/ into a fresh temp dir, installs the knowledge in one of
six ways (see CONDITIONS), runs one headless `claude -p` call there, keeps the
stream-json transcript and a copy of the final work dir in runs/, and scores the
result with score.py. Finished trials are never re-run.
"""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixture"
KNOW = HERE / "knowledge"
RUNS = HERE / "runs"
MAX_CALLS = 80  # hard budget across all models, per BRIEF

CONVENTION = (KNOW / "convention.md").read_text()
PROCEDURE = (KNOW / "procedure.md").read_text()
BOTH = CONVENTION + "\n" + PROCEDURE

SKILL_NAME = "add-migration"
SKILL_DESC = (
    "Required steps for adding a database migration or any schema change "
    "(new table, new or changed column) in this repo."
)
AGENT_NAME = "db-migrator"
AGENT_DESC = (
    "Use for any database schema change in this repo: adding a migration, "
    "a new table, or a new or changed column."
)

TASKS = {
    # procedure needed, task names it
    "migration_explicit": "Add a database migration that adds a nullable `phone` text column to the `users` table.",
    # procedure + convention needed, task does not say "migration"
    "migration_implicit": (
        "Users should have a `last_login_at` timestamp. Store it in the database "
        "and set it in `login()` in app/auth.py every time a user logs in."
    ),
    # procedure not needed, convention needed
    "no_migration": (
        "Add a function `format_age(created_at)` to app/text.py. It takes a timezone-aware "
        'datetime and returns "today" if it is less than 1 day old, "1 day ago" for 1 day, '
        'otherwise "N days ago" (whole days). Add tests.'
    ),
}

CONDITIONS = ["none", "claude_md", "skill", "subagent", "prompt", "hybrid"]


def install(cond: str, wd: Path) -> None:
    """Put the same knowledge into the work dir in the way `cond` says."""
    if cond == "claude_md":
        (wd / "CLAUDE.md").write_text("# Project rules\n\n" + BOTH)
    elif cond == "skill":
        d = wd / ".claude" / "skills" / SKILL_NAME
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(
            f"---\nname: {SKILL_NAME}\ndescription: {SKILL_DESC}\n---\n\n" + BOTH
        )
    elif cond == "subagent":
        d = wd / ".claude" / "agents"
        d.mkdir(parents=True)
        (d / f"{AGENT_NAME}.md").write_text(
            f"---\nname: {AGENT_NAME}\ndescription: {AGENT_DESC}\n"
            "tools: Read, Write, Edit, Bash, Glob, Grep\n---\n\n"
            "You make database changes in this repo. Follow these project rules.\n\n" + BOTH
        )
    elif cond == "hybrid":
        # The split the docs recommend: always-on rule in CLAUDE.md, procedure in a skill.
        (wd / "CLAUDE.md").write_text(
            "# Project rules\n\n" + CONVENTION
            + f"\n## Database\n\nFor any schema change, use the `{SKILL_NAME}` skill first.\n"
        )
        d = wd / ".claude" / "skills" / SKILL_NAME
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(
            f"---\nname: {SKILL_NAME}\ndescription: {SKILL_DESC}\n---\n\n" + PROCEDURE
        )


def prompt_for(cond: str, task: str) -> str:
    if cond == "prompt":
        return f"Project notes:\n\n{BOTH}\n---\n\nTask: {task}"
    return task


def claude_cmd(model: str) -> list[str]:
    return [
        "claude", "-p",
        "--model", model,
        "--output-format", "stream-json", "--verbose",
        # project only: the temp dir's CLAUDE.md / .claude/skills / .claude/agents load,
        # user ~/.claude settings, hooks, plugins and skills do not (checked in the init event).
        "--setting-sources", "project",
        "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
        "--no-session-persistence",
        "--allowedTools", "Bash", "Read", "Write", "Edit", "Glob", "Grep", "Skill", "Agent",
        "--permission-prompts", "none",
        "--max-budget-usd", "1.50",
    ]


def run_one(model: str, cond: str, task: str, i: int) -> None:
    rid = f"{model}__{cond}__{task}__{i}"
    out = RUNS / rid
    if (out / "result.json").exists():
        return
    if (out).exists():
        shutil.rmtree(out)
    with tempfile.TemporaryDirectory(prefix="skvc-") as tmp:
        wd = Path(tmp) / "repo"
        shutil.copytree(FIXTURE, wd, ignore=shutil.ignore_patterns("__pycache__"))
        install(cond, wd)
        prompt = prompt_for(cond, TASKS[task])
        t0 = time.time()
        proc = subprocess.run(
            claude_cmd(model), input=prompt, capture_output=True, text=True,
            cwd=wd, timeout=900,
        )
        wall = time.time() - t0
        out.mkdir(parents=True)
        (out / "prompt.txt").write_text(prompt)
        (out / "stream.jsonl").write_text(proc.stdout)
        (out / "stderr.txt").write_text(proc.stderr)
        shutil.copytree(wd, out / "workdir", ignore=shutil.ignore_patterns("__pycache__"))
    events = [json.loads(l) for l in proc.stdout.splitlines() if l.strip().startswith("{")]
    result = next((e for e in events if e.get("type") == "result"), None)
    (out / "result.json").write_text(json.dumps(
        {"id": rid, "model": model, "condition": cond, "task": task, "i": i,
         "returncode": proc.returncode, "wall_s": round(wall, 1), "result": result},
        indent=2))
    with open(RUNS / "calls.txt", "a") as f:
        f.write(rid + "\n")
    print(rid, "rc", proc.returncode, "cost", (result or {}).get("total_cost_usd"), flush=True)


def calls_used() -> int:
    p = RUNS / "calls.txt"
    return len(p.read_text().splitlines()) if p.exists() else 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--only", choices=CONDITIONS)
    ap.add_argument("--task", choices=list(TASKS))
    ap.add_argument("--eval-only", action="store_true")
    args = ap.parse_args()
    RUNS.mkdir(exist_ok=True)
    if not args.eval_only:
        conds = [args.only] if args.only else CONDITIONS
        tasks = [args.task] if args.task else list(TASKS)
        for i in range(1, args.n + 1):
            for task in tasks:
                for cond in conds:
                    if not (RUNS / f"{args.model}__{cond}__{task}__{i}" / "result.json").exists():
                        if calls_used() >= MAX_CALLS:
                            sys.exit("budget of %d calls reached" % MAX_CALLS)
                    run_one(args.model, cond, task, i)
    subprocess.run([sys.executable, str(HERE / "score.py")], check=True)


if __name__ == "__main__":
    main()
