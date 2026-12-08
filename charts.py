"""Build the article's chart (SVG) from results.json (sonnet runs). Usage: python3 charts.py <out_dir>"""

import json
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONDS = ["none", "claude_md", "skill", "subagent", "prompt", "hybrid"]
LABEL = {"none": "nothing", "claude_md": "CLAUDE.md", "skill": "skill", "subagent": "subagent",
         "prompt": "prompt", "hybrid": "CLAUDE.md + skill"}
BLUE, GRAY, INK, INK2, GRID, SURF = "#2a78d6", "#a8a7a2", "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"


def panels(rows):
    son = [r for r in rows if r["model"] == "sonnet"]
    base = st.mean(r["first_request_ctx_tokens"] for r in son if r["condition"] == "none" and r["task"] == "no_migration")
    out = []
    for c in CONDS:
        mig = [r for r in son if r["condition"] == c and r["task"] != "no_migration"]
        nom = [r for r in son if r["condition"] == c and r["task"] == "no_migration"]
        imp = [r for r in son if r["condition"] == c and r["task"] == "migration_implicit"]
        out.append({
            "c": c,
            "proc": (sum(r["procedure_full"] for r in mig), len(mig)),
            "conv": (sum(r["convention_ok"] for r in nom), len(nom)),
            "extra": st.mean(r["first_request_ctx_tokens"] for r in nom) - base,
            "cost": st.mean(r["cost_usd"] for r in imp),
        })
    return out


def svg(data) -> str:
    W, H = 1400, 560
    left, top, rowh = 250, 150, 62
    cols = [  # (key, title, x0, width, max, fmt)
        ("proc", "Migration procedure followed", 270, 240, 1.0, lambda d: f"{d['proc'][0]}/{d['proc'][1]}"),
        ("conv", "Time rule on unrelated task", 560, 240, 1.0, lambda d: f"{d['conv'][0]}/{d['conv'][1]}"),
        ("extra", "Extra tokens, every request", 850, 220, 600, lambda d: f"+{d['extra']:.0f}"),
        ("cost", "Cost, last_login_at task", 1120, 200, 0.10, lambda d: f"${d['cost']:.3f}"),
    ]
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="{SURF}"/>',
         f'<text x="40" y="58" font-family="Helvetica, Arial, sans-serif" font-size="30" font-weight="bold" fill="{INK}">Same knowledge, six places (Claude Sonnet, 54 runs)</text>',
         f'<text x="40" y="94" font-family="Helvetica, Arial, sans-serif" font-size="20" fill="{INK2}">Procedure: of 6 migration runs. Time rule: of 3 runs. Extra tokens: first request vs. nothing. Cost: mean of 3.</text>']
    for key, title, x0, w, mx, f in cols:
        s.append(f'<text x="{x0}" y="{top - 18}" font-family="Helvetica, Arial, sans-serif" font-size="19" font-weight="bold" fill="{INK}">{title}</text>')
        s.append(f'<line x1="{x0}" y1="{top - 6}" x2="{x0}" y2="{top + rowh * len(data)}" stroke="{GRID}" stroke-width="2"/>')
    for i, d in enumerate(data):
        y = top + i * rowh
        s.append(f'<text x="{left}" y="{y + 34}" text-anchor="end" font-family="Helvetica, Arial, sans-serif" font-size="21" fill="{INK}">{LABEL[d["c"]]}</text>')
        for key, title, x0, w, mx, f in cols:
            v = d[key][0] / d[key][1] if isinstance(d[key], tuple) else d[key]
            bw = max(0.0, min(1.0, v / mx)) * (w - 70)
            color = GRAY if d["c"] == "none" else BLUE
            if bw > 0:
                s.append(f'<rect x="{x0}" y="{y + 14}" width="{bw:.1f}" height="28" rx="4" fill="{color}"/>')
            s.append(f'<text x="{x0 + bw + 8:.1f}" y="{y + 35}" font-family="Helvetica, Arial, sans-serif" font-size="19" fill="{INK2}">{f(d)}</text>')
    s.append("</svg>")
    return "\n".join(s)


def main():
    out = Path(sys.argv[1])
    rows = json.loads((HERE / "results.json").read_text())
    (out / "results-chart.svg").write_text(svg(panels(rows)))
    print("wrote", out / "results-chart.svg")


if __name__ == "__main__":
    main()
