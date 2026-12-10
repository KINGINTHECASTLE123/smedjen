"""Replay the refinement step (workflow 01) on fixed cases and measure the result.

A variant is a git ref: its workflow 01 Code nodes, refine prompt and schema are used as they
were at that ref, so variant A (before PR #110), B (after) and C (prompt/schema v2) are compared
on exactly the same input. Each Ollama call runs alone; before every call the factory must be
idle (no issue in Refining or Building, no agent container).

  python3 factory/eval/refine_eval.py fetch                      # freeze the cases (GitHub)
  python3 factory/eval/refine_eval.py dry  --variant B=main      # build requests only, no model
  python3 factory/eval/refine_eval.py run  --variant A=6dd918d --variant B=main --runs 3
  python3 factory/eval/refine_eval.py summary                    # table per variant
  python3 factory/eval/refine_eval.py blind                      # shuffled outputs for Jacob

Results go to docs/refine-eval/. Needs git, node, gh (fetch only) and Ollama on localhost.
"""

import argparse
import json
import random
import re
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CASES_FILE = Path(__file__).resolve().parent / "refine-cases.json"
OUT = REPO / "docs" / "refine-eval"
RESULTS = OUT / "results.jsonl"
WF = "factory/n8n/workflows/01-refine.json"
PROMPT = "factory/prompts/refine-system.md"
SCHEMA = "factory/prompts/refine-schema.json"
OWNER_REPO = "KINGINTHECASTLE123/smedjen"
HUMAN = "KINGINTHECASTLE123"

# The six cases: five first revisions and one revision with Jacob's feedback.
CASES = [
    {"id": "85-r1", "issue": 85, "comments": 0},
    {"id": "91-r1", "issue": 91, "comments": 0},
    {"id": "96-r1", "issue": 96, "comments": 0},
    {"id": "102-r1", "issue": 102, "comments": 0},
    {"id": "107-r1", "issue": 107, "comments": 0},
    {"id": "107-r2", "issue": 107, "comments": 2},  # spec rev 1 + Jacob's first comment
]
# Words that mean invented functionality, per case
FORBIDDEN = {"107-r1": ["delet"], "107-r2": ["delet"]}
# Jacob's feedback points in 107-r2, checked on the spec JSON (approximate; Jacob checks too)
FEEDBACK_107 = [
    ("no deleting", lambda s, t: "delet" not in json.dumps(s["acceptance_criteria"]).lower()),
    # Jacob's point 2: one criterion per issue criterion (5) plus his two edge cases = 7 in total.
    # Not the factory's general limit (7 automatic + 1 manual), which "passes" checks.
    ("criteria count as in feedback (5+2)", lambda s, t: len(s["acceptance_criteria"]) <= 7),
    ("budget.js functions named", lambda s, t: all(x in t for x in ("budget.js", "savebudget", "loadbudget", "monthsummary"))),
    ("equal spending is within budget", lambda s, t: bool(re.search(r"(equal|up to and including)[^.]*inden for budget|inden for budget[^.]*(equal|up to and including)", t))),
    ("invalid budget cases", lambda s, t: all(x in t for x in ("empty", "zero", "negative"))),
]

HARNESS = """
const data = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));
const wrap = v => (Array.isArray(v) ? v : [v]).map(json => ({ json }));
const $input = { first: () => wrap(data.input)[0], all: () => wrap(data.input) };
const $ = (name) => ({ first: () => wrap(data[name])[0], all: () => wrap(data[name]) });
const $runIndex = data.runIndex || 0;
(async () => {
%s
})().then(items => process.stdout.write(JSON.stringify(items)));
"""


# ---------- helpers ----------

def sh(*cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, check=True, **kw).stdout


def gh_json(path):
    return json.loads(sh("gh", "api", "--paginate", path).replace("][", ","))


def at_ref(ref, path):
    return sh("git", "-C", str(REPO), "show", f"{ref}:{path}")


def load_variant(ref):
    wf = json.loads(at_ref(ref, WF))
    nodes = {n["name"]: n for n in wf["nodes"]}
    cfg = {}
    for a in nodes["Config"]["parameters"]["assignments"]["assignments"]:
        cfg[a["name"]] = json.loads(a["value"]) if a["type"] == "array" else a["value"]
    code = {n: nodes[n]["parameters"]["jsCode"] for n in ("Classify issues", "Build request", "Parse spec", "Build retry", "Render spec")}
    return {"ref": ref, "commit": sh("git", "-C", str(REPO), "rev-parse", "--short", ref).strip(),
            "config": cfg, "code": code, "prompt": at_ref(ref, PROMPT), "schema": at_ref(ref, SCHEMA)}


def node(code, data):
    """Runs one n8n Code node's JavaScript with node and returns its items' json."""
    with tempfile.TemporaryDirectory() as d:
        Path(d, "n.js").write_text(HARNESS % code, encoding="utf-8")
        Path(d, "d.json").write_text(json.dumps(data), encoding="utf-8")
        out = subprocess.run(["node", f"{d}/n.js", f"{d}/d.json"], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(out.stderr)
    return [i["json"] for i in json.loads(out.stdout)]


def issue_acs(body):
    """Number of acceptance criteria bullets in Jacob's issue."""
    lines, n, inside = str(body).splitlines(), 0, False
    for line in lines:
        if re.search(r"(?i)accept(ance criteria|kriterier)", line):
            inside = True
            continue
        if inside and line.strip().startswith("- "):
            n += 1
        elif inside and line.strip() and not line.startswith(" "):
            break
    return n


# ---------- fetch: freeze the cases ----------

def fetch(_args):
    issues = [i for i in gh_json(f"repos/{OWNER_REPO}/issues?state=all&creator={HUMAN}&per_page=100") if "pull_request" not in i]
    slim = lambda i: {k: i.get(k) for k in ("number", "title", "body", "state", "state_reason")} | {
        "labels": [{"name": l["name"]} for l in i["labels"]], "user": {"login": i["user"]["login"]}}
    cases = []
    for c in CASES:
        thread = gh_json(f"repos/{OWNER_REPO}/issues/{c['issue']}/comments?per_page=100")
        # The issue list as it was: older issues as they are now, the case issue in Refining
        listed = [slim(i) for i in issues if i["number"] < c["issue"]]
        me = slim(next(i for i in issues if i["number"] == c["issue"]))
        me.update(state="open", state_reason=None, labels=[{"name": "Refining"}])
        cases.append({**c, "issue_acs": issue_acs(me["body"]), "issues": listed + [me],
                      "thread": [{"id": x["id"], "created_at": x["created_at"], "user": {"login": x["user"]["login"]},
                                  "body": x["body"]} for x in thread[: c["comments"]]]})
    CASES_FILE.write_text(json.dumps(cases, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(cases)} cases to {CASES_FILE.relative_to(REPO)}")


# ---------- one replay ----------

def build(v, case):
    issues = case["issues"]
    if v["config"].get("scope_label"):  # since refine-v3: only issues with the scope label are refined
        scope = {"name": v["config"]["scope_label"]}
        issues = [i | {"labels": i["labels"] + [scope]} if i["number"] == case["issue"] else i for i in issues]
    cls = node(v["code"]["Classify issues"], {"Config": v["config"], "input": issues})
    b = [o for o in cls if o["branch"] == "B" and o["number"] == case["issue"]]
    req = node(v["code"]["Build request"], {
        "Config": v["config"], "Classify issues": b, "Get comments (B)": case["thread"],
        "Get system prompt": {"data": v["prompt"]}, "Get schema": {"data": v["schema"]}})[0]
    return b, req


def factory_busy():
    busy = gh_json(f"repos/{OWNER_REPO}/issues?state=open&per_page=100")
    states = {l["name"] for i in busy for l in i["labels"]}
    if states & {"Refining", "Building"}:
        return "an issue is in " + "/".join(sorted(states & {"Refining", "Building"}))
    if "smedjen-agent-issue" in sh("docker", "ps", "--format", "{{.Names}}"):
        return "an agent container is running"
    return None


def ollama_mem_mb():
    """Memory of the Ollama processes as Activity Monitor shows it (top's MEM column).
    The model itself runs in Ollama's llama-server process, so that one is counted too."""
    total = 0.0
    for line in sh("top", "-l", "1", "-s", "0", "-stats", "command,mem").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].lower().startswith(("ollama", "llama-server")):
            m = re.match(r"([\d.]+)([KMG])", parts[-1])
            if m:
                total += float(m[1]) * {"K": 1 / 1024, "M": 1, "G": 1024}[m[2]]
    return round(total)


def free_percent():
    m = re.search(r"free percentage: (\d+)%", sh("memory_pressure", "-Q"))
    return int(m[1]) if m else None


def call(url, body):
    """One Ollama call, alone; samples memory every 2 s while it runs."""
    peak, low, stop = [0], [100], threading.Event()

    def sample():
        while not stop.is_set():
            peak[0] = max(peak[0], ollama_mem_mb())
            f = free_percent()
            if f is not None:
                low[0] = min(low[0], f)
            stop.wait(2)

    t = threading.Thread(target=sample, daemon=True)
    t.start()
    start = time.time()
    try:
        req = urllib.request.Request(f"{url}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=900) as r:
            resp = json.loads(r.read())
    except Exception as e:  # recorded, never hides the run
        resp = {"error": {"message": str(e)}}
    stop.set()
    t.join()
    ps = sh("ollama", "ps")
    size = re.search(r"qwen\S*\s+\S+\s+([\d.]+ [KMG]B)", ps)
    return resp, {"seconds": round(time.time() - start, 1), "load_seconds": round((resp.get("load_duration") or 0) / 1e9, 1), "tokens_in": resp.get("prompt_eval_count"),
                  "tokens_out": resp.get("eval_count"), "ollama_peak_mb": peak[0], "free_low_pct": low[0],
                  "ollama_ps_size": size[1] if size else None}


def replay(v, case, url, num_ctx):
    b, req = build(v, case)
    row = {"variant_ref": v["ref"], "commit": v["commit"], "case": case["id"], "calls": [], "too_big": bool(req.get("tooBig"))}
    if row["too_big"]:
        row["error"] = req.get("error")
        return row
    req["body"]["options"]["num_ctx"] = num_ctx  # the same for every variant (8192)
    resp, m = call(url, req["body"])
    row["calls"].append(m)
    p = node(v["code"]["Parse spec"], {"input": resp, "runIndex": 0, "Build request": req})[0]
    row["valid_first"] = p["ok"]
    if not p["ok"]:
        row["first_error"] = p["error"]
        retry = node(v["code"]["Build retry"], {"Build request": req, "input": p})[0]
        retry["body"]["options"]["num_ctx"] = num_ctx
        resp, m = call(url, retry["body"])
        row["calls"].append(m)
        p = node(v["code"]["Parse spec"], {"input": resp, "runIndex": 1, "Build request": req})[0]
    row["ok"] = p["ok"]
    row["error"] = None if p["ok"] else p["error"]
    row["warnings"] = p.get("warnings", [])
    row["spec"] = p.get("spec")
    if p["ok"]:
        p.setdefault("tokens", {"in": resp.get("prompt_eval_count"), "out": resp.get("eval_count")})
        row["markdown"] = node(v["code"]["Render spec"], {"Config": v["config"], "Build request": req,
                                                          "Classify issues": b, "input": p})[0]["comment"]
    row["score"] = score(case, row.get("spec"), num_ctx, row["calls"])
    return row


# ---------- scoring ----------

def score(case, spec, num_ctx, calls):
    s = {"over_ctx": any((c["tokens_in"] or 0) + (c["tokens_out"] or 0) > num_ctx for c in calls),
         "max_ctx_used": max(((c["tokens_in"] or 0) + (c["tokens_out"] or 0) for c in calls), default=0)}
    if not spec:
        return s | {"passes": False}
    acs = spec["acceptance_criteria"]
    # Schema v3 (refine-v3) marks a criterion "test" or "manual" and names no test; older
    # variants wrote "manual: ..." or a test path, so their scores stay as they were.
    v3 = all(a["check"] in ("test", "manual") for a in acs)
    manual = [i for i, a in enumerate(acs) if (a["check"] == "manual" if v3 else re.match(r"(?i)`?manual\s*:", a["check"].strip()))]
    names = [] if v3 else [a["check"].replace("`", "").strip().lower() for i, a in enumerate(acs) if i not in manual]
    node_acs = [a for i, a in enumerate(acs) if i not in manual]
    calls_named = [a for a in node_acs if re.search(r"\b[a-z]\w*\(", " ".join((a["given"], a["when"], a["then"])))]
    text = json.dumps(spec, ensure_ascii=False).lower()
    s.update({
        "ac_count": len(acs), "issue_acs": case["issue_acs"],
        "ac_within": len(acs) <= max(case["issue_acs"] + 3, 4),
        "manual_count": len(manual), "manual_ok": len(manual) <= 1 and (not manual or manual[0] == len(acs) - 1),
        "unique_names": len(names) == len(set(names)),
        "node_call_share": round(len(calls_named) / len(node_acs), 2) if node_acs else None,
        "forbidden": [w for w in FORBIDDEN.get(case["id"], []) if w in json.dumps(acs).lower()],
    })
    if case["id"] == "107-r2":
        s["feedback"] = {name: bool(f(spec, text)) for name, f in FEEDBACK_107}
    s["passes"] = s["ac_within"] and s["manual_ok"] and s["unique_names"] and not s["forbidden"] and not s["over_ctx"]
    return s


# ---------- commands ----------

def variants(args):
    out = []
    for v in args.variant:
        name, _, ref = v.partition("=")
        out.append((name, load_variant(ref or name)))
    return out


def load_cases():
    return json.loads(CASES_FILE.read_text(encoding="utf-8"))


def dry(args):
    for name, v in variants(args):
        for case in load_cases():
            _, req = build(v, case)
            chars = sum(len(m["content"]) for m in req["body"]["messages"])
            print(f"{name} {case['id']:7} prompt {chars:6} chars ≈ {round(chars / 4.3):5} tokens"
                  f"{'  TOO BIG' if req.get('tooBig') else ''}{'  trimmed: ' + ', '.join(req['trimmed']) if req.get('trimmed') else ''}")


def run(args):
    OUT.mkdir(parents=True, exist_ok=True)
    cases = [c for c in load_cases() if not args.case or c["id"] in args.case]
    plan = [(name, v, c, r) for r in range(1, args.runs + 1) for c in cases for name, v in variants(args)]
    print(f"{len(plan)} replays, one Ollama call at a time, num_ctx {args.num_ctx}")
    for i, (name, v, case, r) in enumerate(plan, 1):
        while (why := factory_busy()):
            print(f"  waiting: {why}")
            time.sleep(60)
        row = replay(v, case, args.ollama, args.num_ctx)
        row.update(variant=name, run=r, at=time.strftime("%Y-%m-%dT%H:%M:%S"))
        with RESULTS.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        c = row["calls"][-1] if row["calls"] else {}
        print(f"[{i}/{len(plan)}] {name} {case['id']} run {r}: ok={row.get('ok')} passes={row['score'].get('passes') if 'score' in row else None} "
              f"calls={len(row['calls'])} tokens={c.get('tokens_in')}+{c.get('tokens_out')} {c.get('seconds')} s "
              f"ollama {c.get('ollama_peak_mb')} MB, free ≥ {c.get('free_low_pct')} %")


def summary(_args):
    rows = [json.loads(l) for l in RESULTS.read_text(encoding="utf-8").splitlines() if l.strip()]
    cases = {c["id"]: c for c in load_cases()}
    for r in rows:  # score again from the saved spec, so changed checks apply to old runs too
        r["score"] = score(cases[r["case"]], r.get("spec"), 8192, r["calls"])
    by = {}
    for r in rows:
        by.setdefault(r["variant"], []).append(r)
    pct = lambda xs: f"{round(100 * sum(xs) / len(xs))} %" if xs else "–"
    mean = lambda xs: round(statistics.mean(xs), 1) if xs else "–"
    lines = ["| Variant | Replays | Valid 1st try | Passes checks | Criteria (mean) | ≤1 manual, last | Unique names | Node ACs with a call | Over num_ctx | Tokens in (mean) | Tokens out (mean) | Seconds without model load (mean) | Ollama peak MB (max) | Free memory % (min) |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name in sorted(by):
        rs = by[name]
        sc = [r["score"] for r in rs if "score" in r]
        calls = [c for r in rs for c in r["calls"]]
        lines.append("| " + " | ".join(str(x) for x in [
            f"{name} ({rs[0]['commit']})", len(rs), pct([bool(r.get("valid_first")) for r in rs]),
            pct([s.get("passes", False) for s in sc]), mean([s["ac_count"] for s in sc if "ac_count" in s]),
            pct([s["manual_ok"] for s in sc if "manual_ok" in s]), pct([s["unique_names"] for s in sc if "unique_names" in s]),
            mean([s["node_call_share"] for s in sc if s.get("node_call_share") is not None]),
            pct([s["over_ctx"] for s in sc]), mean([c["tokens_in"] for c in calls if c["tokens_in"]]),
            mean([c["tokens_out"] for c in calls if c["tokens_out"]]), mean([sum(c["seconds"] - c.get("load_seconds", 0) for c in r["calls"]) for r in rs]),
            max((c["ollama_peak_mb"] for c in calls), default="–"), min((c["free_low_pct"] for c in calls), default="–")]) + " |")
    fb = [(r["variant"], r["score"]["feedback"]) for r in rows if r.get("score", {}).get("feedback")]
    if fb:
        lines += ["", "107-r2, Jacob's feedback points applied:", ""]
        for name in sorted(by):
            got = [f for v, f in fb if v == name]
            if got:
                lines.append(f"- {name}: " + ", ".join(f"{k} {sum(g[k] for g in got)}/{len(got)}" for k in got[0]))
    text = "\n".join(lines) + "\n"
    (OUT / "summary.md").write_text(text, encoding="utf-8")
    print(text)


def strip_meta(md):
    """Removes what could reveal the variant: the marker, n8n's warning line, the footer with
    model, time and tokens, and the "Changes from your feedback" section (only schema v2 has it)."""
    out, skip = [], False
    for line in md.splitlines():
        if line.startswith("### "):
            skip = line == "### Changes from your feedback"
        if skip or line.startswith("<!-- smedjen:") or line.startswith("<sub>") or line.startswith("> ⚠️ **n8n check:**"):
            continue
        out.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def blind(args):
    rows = [json.loads(l) for l in RESULTS.read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = [r for r in rows if r.get("markdown") and (not args.case or r["case"] in args.case)]
    random.SystemRandom().shuffle(rows)  # nobody, including the harness author, picks the order
    d = OUT / args.name
    d.mkdir(parents=True, exist_ok=True)
    cases = {c["id"]: c for c in load_cases()}
    parts = ["# Blind review\n",
             "Score each spec 0, 1 or 2 on three points:\n",
             "- **Idea:** understands what the issue wants (2 = fully, 1 = partly, 0 = misunderstands).",
             "- **Scope:** builds what was asked, no more and no less; for revision 2 also: follows Jacob's feedback.",
             "- **Buildable:** a coding agent can build and test it without asking.\n",
             "Model, variant, time, tokens and n8n's warnings are hidden. Do not open `key.json` before you have scored all specs.\n"]
    shown = set()
    for cid in sorted({r["case"] for r in rows}):
        c = cases[cid]
        me = next(i for i in c["issues"] if i["number"] == c["issue"])
        if c["issue"] not in shown:
            parts.append(f"\n## Basis: issue #{c['issue']} as Jacob wrote it\n\n**{me['title']}**\n\n{me['body']}\n")
            shown.add(c["issue"])
        humans = [t for t in c["thread"] if not t["body"].lstrip().startswith("<!-- smedjen:")]
        if humans:
            parts.append(f"\n## Basis for revision 2: Jacob's feedback on revision 1\n\n" + "\n\n".join(h["body"] for h in humans) + "\n")
    key = {}
    for i, r in enumerate(rows, 1):
        rid = f"S{i:02}"
        key[rid] = {"variant": r["variant"], "case": r["case"], "run": r["run"]}
        rev = "revision 2, after Jacob's feedback" if r["case"].endswith("-r2") else "revision 1"
        parts.append(f"\n---\n\n# {rid} ({rev})\n\n**Idea:** __ · **Scope:** __ · **Buildable:** __ · **Note:** \n\n{strip_meta(r['markdown'])}\n")
    (d / "review.md").write_text("\n".join(parts) + "\n", encoding="utf-8")
    (d / "key.json").write_text(json.dumps(key, indent=1) + "\n", encoding="utf-8")
    print(f"{len(rows)} specs in {d.relative_to(REPO)}/review.md (key in key.json: do not open before scoring)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch")
    for name in ("dry", "run"):
        p = sub.add_parser(name)
        p.add_argument("--variant", action="append", required=True, help="NAME=gitref, e.g. A=6dd918d")
        if name == "run":
            p.add_argument("--runs", type=int, default=3)
            p.add_argument("--case", action="append", help="only these case ids")
            p.add_argument("--num-ctx", type=int, default=8192)
            p.add_argument("--ollama", default="http://localhost:11434")
    sub.add_parser("summary")
    b = sub.add_parser("blind")
    b.add_argument("--case", action="append", help="only these case ids")
    b.add_argument("--name", default="blind", help="folder under docs/refine-eval/")
    args = ap.parse_args(argv)
    {"fetch": fetch, "dry": dry, "run": run, "summary": summary, "blind": blind}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
