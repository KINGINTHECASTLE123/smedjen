"""Workflow 01 for MyBudget: Config and Render spec (schema v3: criteria marked test or manual).

Render spec's JavaScript is run with `node` through a small harness that stands in for
n8n's `$input` and `$()`, with Config read from the workflow JSON.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
WORKFLOW = REPO / "factory" / "n8n" / "workflows" / "01-refine.json"

NODE_CMD = "node --test 'mybudget/tests/**/*.test.js'"

HARNESS = """
const data = JSON.parse(process.argv[2]);
const $input = { first: () => ({ json: data.input }) };
const $ = (name) => ({ first: () => ({ json: data[name] }), all: () => [{ json: data[name] }] });
(async () => {
%s
})().then(items => process.stdout.write(JSON.stringify(items)));
"""


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def nodes_by_name(wf):
    return {n["name"]: n for n in wf["nodes"]}


def config(wf):
    """Config as n8n hands it on: array values parsed."""
    out = {}
    for a in nodes_by_name(wf)["Config"]["parameters"]["assignments"]["assignments"]:
        out[a["name"]] = json.loads(a["value"]) if a["type"] == "array" else a["value"]
    return out


def spec(checks, constraints=(), requirements=("Show the sum of all expenses.",)):
    return {
        "title": "Sum of expenses", "goal": "g", "why": "w", "context": "c",
        "requirements": list(requirements), "constraints": list(constraints),
        "acceptance_criteria": [
            {"id": f"AC{i + 1}", "given": "a", "when": "b", "then": "c", "check": c} for i, c in enumerate(checks)
        ],
        "applied_feedback": [], "depends_on": [], "out_of_scope": [], "questions": [],
        "size": "S", "advice": "none",
    }


def render(tmp_path, s):
    if shutil.which("node") is None:
        pytest.fail("node is not installed")
    wf = load(WORKFLOW)
    code = nodes_by_name(wf)["Render spec"]["parameters"]["jsCode"]
    data = {
        "Config": config(wf),
        "Build request": {"number": 90, "rev": 1, "startedAt": 0, "lastCommentId": None, "body": {"model": "qwen3:14b"}},
        "Classify issues": {"branch": "B", "known": [{"number": 90, "state": "Refining"}]},
        "input": {"spec": s, "attempt": 1},
    }
    script = tmp_path / "render.js"
    script.write_text(HARNESS % code, encoding="utf-8")
    proc = subprocess.run(["node", str(script), json.dumps(data)], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)[0]["json"]


def section(md, title):
    return md.split(f"### {title}\n", 1)[1].split("\n### ", 1)[0]


def test_product_task_with_automatic_and_manual_criteria(tmp_path):
    out = render(tmp_path, spec(["test", "manual"]))

    assert out["kind"] == "product"
    md = out["comment"]
    assert "kind=product" in md.splitlines()[0]
    assert "- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN." in md
    assert "- Do not modify anything under factory/ or .github/." in md
    assert "| AC1 | a | b | c | Automatic test |" in md
    assert "| AC2 | a | b | c | Manual |" in md
    assert f"_Automatic criteria run with `{NODE_CMD}`. The coding agent chooses" in md
    assert section(md, "Questions for Jacob").strip() == "_None._"


def test_spec_has_no_test_plan_or_coverage_and_the_v3_section_order(tmp_path):
    md = render(tmp_path, spec(["test"]))["comment"]
    heads = [l[4:] for l in md.splitlines() if l.startswith("### ")]
    assert heads == ["Context", "Requirements", "Acceptance criteria", "Constraints", "Dependencies",
                     "Out of scope", "Questions for Jacob", "Size and advice"]
    assert "Test plan" not in md and "Coverage" not in md


def test_models_own_standard_rules_are_dropped_but_task_rules_kept(tmp_path):
    out = render(tmp_path, spec(
        ["test"],
        constraints=["Do not use npm packages.", "Do not change how income is stored."],
        requirements=["Show the total of all expenses.", "Only use npm packages that are installed."],
    ))

    md = out["comment"]
    constraints = section(md, "Constraints")
    assert "Do not use npm packages." not in constraints
    assert "- Do not change how income is stored." in constraints
    assert section(md, "Requirements").strip() == "1. Show the total of all expenses."
