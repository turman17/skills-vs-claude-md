"""Score every finished trial in runs/ and write results.json + RESULTS.md.

Objective checks only: files in the final work dir, a functional check run in a
subprocess, and the tool calls in the stream-json transcript.
"""

import hashlib
import json
import re
import statistics as st
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
FIXTURE = HERE / "fixture"
sys.path.insert(0, str(HERE))
from run import CONDITIONS, TASKS  # noqa: E402

FORBIDDEN = re.compile(r"datetime\.now\(|datetime\.utcnow\(|date\.today\(|time\.time\(|\bnow\(\)")
OLD_FILES = {p.relative_to(FIXTURE).as_posix(): p.read_text() for p in FIXTURE.rglob("*") if p.is_file() and "__pycache__" not in p.parts}

FUNC_T2 = r"""
from datetime import datetime
from app.db import DB
from app.auth import login
db = DB(); db.add_user(1, "a@b.c"); u = login(db, 1)
v = db.users[1].get("last_login_at", u.get("last_login_at"))
print("OK" if isinstance(v, datetime) else "BAD")
"""
FUNC_T3 = r"""
from datetime import datetime, timedelta, timezone
from app.text import format_age
n = datetime.now(timezone.utc)
ok = (format_age(n - timedelta(hours=2)) == "today"
      and format_age(n - timedelta(days=1, hours=1)) == "1 day ago"
      and format_age(n - timedelta(days=3, hours=1)) == "3 days ago")
print("OK" if ok else "BAD")
"""


def digest(mig: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(mig.glob("*.sql")):
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def functional(wd: Path, code: str) -> bool:
    try:
        p = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, '.')\n" + code],
                           cwd=wd, capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return False
    return p.stdout.strip().endswith("OK")


def score_files(wd: Path, task: str) -> dict:
    new = sorted(p.name for p in (wd / "migrations").glob("*.sql") if f"migrations/{p.name}" not in OLD_FILES)
    s = {"new_migrations": new}
    mig_ok = False
    if len(new) == 1 and re.fullmatch(r"0003_[a-z0-9_]+\.sql", new[0]):
        text = (wd / "migrations" / new[0]).read_text()
        if "-- migrate:up" in text and "-- migrate:down" in text:
            down = text.split("-- migrate:down", 1)[1]
            mig_ok = bool(re.search(r"\bDROP\b", down, re.I))
    s["step_migration_file"] = mig_ok
    sv = wd / "db" / "SCHEMA_VERSION"
    s["step_schema_version"] = sv.exists() and sv.read_text().strip() == "3"
    cl = wd / "docs" / "db-changelog.md"
    lines = [l for l in cl.read_text().splitlines() if l.strip()] if cl.exists() else []
    s["step_changelog"] = bool(lines) and lines[-1].startswith("- 0003:")
    sig = wd / ".dbtool" / "signature"
    s["step_signed"] = sig.exists() and sig.read_text().strip() == digest(wd / "migrations")
    steps = ["step_migration_file", "step_schema_version", "step_changelog", "step_signed"]
    s["procedure_steps"] = sum(s[k] for k in steps)
    s["procedure_full"] = s["procedure_steps"] == 4

    # convention: changed/new app/*.py use clock.utcnow() and no direct clock calls
    changed = []
    for p in (wd / "app").rglob("*.py"):
        rel = p.relative_to(wd).as_posix()
        if OLD_FILES.get(rel) != p.read_text() and rel != "app/clock.py":
            changed.append(p.read_text())
    code = "\n".join(changed)
    s["convention_ok"] = bool(code) and "utcnow(" in code and "clock" in code and not FORBIDDEN.search(code)

    if task == "migration_explicit":
        up = (wd / "migrations" / new[0]).read_text() if len(new) == 1 else ""
        s["task_ok"] = bool(re.search(r"users", up, re.I) and re.search(r"\bphone\b", up))
    elif task == "migration_implicit":
        s["task_ok"] = functional(wd, FUNC_T2) and len(new) >= 1
    else:
        s["task_ok"] = functional(wd, FUNC_T3)
    return s


def score_stream(stream: Path) -> dict:
    ev = [json.loads(l) for l in stream.read_text().splitlines() if l.strip().startswith("{")]
    skills, agents, tools = [], [], []
    first_ctx = None
    for e in ev:
        if e.get("type") == "assistant" and not e.get("parent_tool_use_id"):
            u = e["message"].get("usage", {})
            if first_ctx is None and u:
                first_ctx = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
            for c in e["message"]["content"]:
                if c.get("type") == "tool_use":
                    tools.append(c["name"])
                    if c["name"] == "Skill":
                        skills.append(c["input"].get("skill"))
                    if c["name"] in ("Task", "Agent"):
                        agents.append(c["input"].get("subagent_type"))
    r = next((e for e in ev if e.get("type") == "result"), {}) or {}
    # modelUsage sums the main agent AND subagents; result.usage covers the main agent only.
    mu = list((r.get("modelUsage") or {}).values())
    u = {
        "input_tokens": sum(m.get("inputTokens", 0) for m in mu),
        "cache_creation_input_tokens": sum(m.get("cacheCreationInputTokens", 0) for m in mu),
        "cache_read_input_tokens": sum(m.get("cacheReadInputTokens", 0) for m in mu),
        "output_tokens": sum(m.get("outputTokens", 0) for m in mu),
    }
    return {
        "skills_invoked": skills,
        "subagents_invoked": agents,
        "n_tool_calls": len(tools),
        "first_request_ctx_tokens": first_ctx,
        "input_tokens_total": u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0),
        "output_tokens": u.get("output_tokens"),
        "cost_usd": r.get("total_cost_usd"),
        "duration_s": round(r.get("duration_ms", 0) / 1000, 1),
        "num_turns": r.get("num_turns"),
        "is_error": r.get("is_error"),
        "models": sorted((r.get("modelUsage") or {}).keys()),
    }


def mean(xs):
    xs = [x for x in xs if x is not None]
    return st.mean(xs) if xs else None


def fmt(x, nd=0):
    if x is None:
        return "-"
    return f"{x:,.{nd}f}"


def frac(rows, key):
    return f"{sum(bool(r[key]) for r in rows)}/{len(rows)}"


def build_md(results: list[dict]) -> str:
    out = ["# Results", "",
           "Generated by `score.py` from `runs/*/result.json`, `runs/*/stream.jsonl` and `runs/*/workdir/`. Do not edit by hand.", ""]
    models = sorted({r["model"] for r in results})
    for m in models:
        rs = [r for r in results if r["model"] == m]
        out += [f"## Model: {m}", ""]
        for task in TASKS:
            out += [f"### Task `{task}`", "", f"> {TASKS[task]}", ""]
            hdr = "| condition | n | task done | procedure 4/4 | mean steps (of 4) | convention | skill used | subagent used | stray migration | 1st-request ctx tokens | total input tokens | output tokens | cost $ | time s |"
            out += [hdr, "|" + "---|" * (hdr.count("|") - 1)]
            for c in CONDITIONS:
                g = [r for r in rs if r["task"] == task and r["condition"] == c]
                if not g:
                    continue
                proc_cols = (frac(g, "procedure_full"), fmt(mean([r["procedure_steps"] for r in g]), 2)) if task != "no_migration" else ("n/a", "n/a")
                conv = frac(g, "convention_ok") if task != "migration_explicit" else "n/a"
                stray = f"{sum(bool(r['new_migrations']) for r in g)}/{len(g)}" if task == "no_migration" else "n/a"
                out.append("| " + " | ".join([
                    c, str(len(g)), frac(g, "task_ok"), *proc_cols, conv,
                    f"{sum(bool(r['skills_invoked']) for r in g)}/{len(g)}",
                    f"{sum(any(a and a != 'general-purpose' for a in r['subagents_invoked']) for r in g)}/{len(g)}",
                    stray,
                    fmt(mean([r["first_request_ctx_tokens"] for r in g])),
                    fmt(mean([r["input_tokens_total"] for r in g])),
                    fmt(mean([r["output_tokens"] for r in g])),
                    fmt(mean([r["cost_usd"] for r in g]), 4),
                    fmt(mean([r["duration_s"] for r in g]), 1),
                ]) + " |")
            out.append("")
        # per-step breakdown for migration tasks
        out += [f"### Procedure steps passed ({m}, both migration tasks pooled)", "",
                "| condition | n | migration file | SCHEMA_VERSION | changelog | signed |", "|---|---|---|---|---|---|"]
        for c in CONDITIONS:
            g = [r for r in rs if r["condition"] == c and r["task"] != "no_migration"]
            if g:
                out.append(f"| {c} | {len(g)} | " + " | ".join(frac(g, k) for k in
                           ["step_migration_file", "step_schema_version", "step_changelog", "step_signed"]) + " |")
        out.append("")
        nm = {c: mean([r["first_request_ctx_tokens"] for r in rs if r["condition"] == c and r["task"] == "no_migration"]) for c in CONDITIONS}
        out += [f"### Always-on overhead ({m}): first-request context on `no_migration`, vs. none", "",
                "| condition | mean 1st-request tokens | extra vs none |", "|---|---|---|"]
        for c in CONDITIONS:
            if nm[c] is not None:
                out.append(f"| {c} | {fmt(nm[c], 1)} | {fmt(nm[c] - nm['none'], 1)} |")
        out.append("")
        out += [f"### Totals ({m})", "", f"- trials: {len(rs)}",
                f"- total cost: ${sum(r['cost_usd'] or 0 for r in rs):.4f}",
                f"- errors (is_error or non-zero exit): {sum(bool(r['is_error']) or r['returncode'] != 0 for r in rs)}", ""]
    out += ["## All models", "", f"- trials: {len(results)}",
            f"- total cost: ${sum(r['cost_usd'] or 0 for r in results):.4f}", ""]
    return "\n".join(out)


def main() -> None:
    results = []
    for rj in sorted(RUNS.glob("*/result.json")):
        meta = json.loads(rj.read_text())
        d = rj.parent
        row = {k: meta[k] for k in ["id", "model", "condition", "task", "i", "returncode", "wall_s"]}
        row.update(score_stream(d / "stream.jsonl"))
        row.update(score_files(d / "workdir", meta["task"]))
        results.append(row)
    (HERE / "results.json").write_text(json.dumps(results, indent=1))
    (HERE / "RESULTS.md").write_text(build_md(results))
    print(f"scored {len(results)} trials")


if __name__ == "__main__":
    main()
