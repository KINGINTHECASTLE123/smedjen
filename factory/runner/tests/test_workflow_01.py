"""Workflow 01 for MyBudget: Config and Render spec accept JavaScript product tasks.

Render spec's JavaScript is run with `node` through a small harness that stands in for
n8n's `$input` and `$()`, with Config read from the workflow JSON. The workflow is
compared with a copy taken before the change (fixtures/01-before.json), so only the
three Config values and Render spec differ.
"""

import copy
import json
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
WORKFLOW = REPO / "factory" / "n8n" / "workflows" / "01-refine.json"
BEFORE = Path(__file__).resolve().parent / "fixtures" / "01-before.json"

NODE_CMD = "node --test 'mybudget/tests/**/*.test.js'"
PYTEST_CMD = "python -m pytest factory/runner/tests -q"
CHANGED_CONFIG = {"constraints_product", "constraints_factory", "test_cmd_product"}
# Operational: set to the issues being worked on, so it changes with every new task.
OPERATIONAL_CONFIG = {"only_issues"}
# Nodes changed for the small context and rule checks (test_workflow_01_context.py)
CONTEXT_CHANGE = ("Classify issues", "Build request", "Parse spec", "Build retry", "Post failure notice", "Overview")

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


def spec(checks, constraints=(), requirements=("Add sumExpenses(expenses) to mybudget/js/budget.js.",)):
    return {
        "title": "Sum of expenses", "goal": "g", "why": "w", "context": "c",
        "requirements": list(requirements), "constraints": list(constraints),
        "acceptance_criteria": [
            {"id": f"AC{i + 1}", "given": "a", "when": "b", "then": "c", "check": c} for i, c in enumerate(checks)
        ],
        "test_plan": "Create the test file.", "depends_on": [], "out_of_scope": [], "questions": [],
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


def test_js_product_task(tmp_path):
    out = render(tmp_path, spec(["mybudget/tests/budget.test.js::sums all expenses"]))

    assert out["kind"] == "product"
    md = out["comment"]
    assert "kind=product" in md.splitlines()[0]
    assert "- Plain HTML, CSS and JavaScript only: no npm packages, build step or CDN." in md
    assert "- Do not modify anything under factory/ or .github/." in md
    assert "| AC1 | a | b | c | `mybudget/tests/budget.test.js::sums all expenses` |" in md
    assert f"Run: `{NODE_CMD}`" in section(md, "Test plan")
    assert section(md, "Questions for Jacob").strip() == "_None._"


def test_bare_js_test_file_gets_the_product_folder(tmp_path):
    out = render(tmp_path, spec(["budget.test.js::sums all expenses", "tests/budget.test.js::empty list gives 0"]))

    md = out["comment"]
    assert out["kind"] == "product"
    assert "`mybudget/tests/budget.test.js::sums all expenses`" in md
    assert "`mybudget/tests/budget.test.js::empty list gives 0`" in md
    assert "test paths completed by n8n" in md


def test_node_prefix_and_backticks_are_stripped(tmp_path):
    out = render(tmp_path, spec(["`node --test mybudget/tests/budget.test.js::sums all expenses`"]))

    assert out["kind"] == "product"
    assert "| `mybudget/tests/budget.test.js::sums all expenses` |" in out["comment"]


def test_manual_check_is_a_product_check_without_backticks(tmp_path):
    out = render(tmp_path, spec([
        "mybudget/tests/budget.test.js::sums all expenses",
        "manual: open the dashboard and see the sidebar on the left",
    ]))

    md = out["comment"]
    assert out["kind"] == "product"
    assert "| AC2 | a | b | c | manual: open the dashboard and see the sidebar on the left |" in md
    assert section(md, "Questions for Jacob").strip() == "_None._"


def test_factory_task_is_unchanged(tmp_path):
    out = render(tmp_path, spec(["factory/runner/tests/test_app.py::test_health"], requirements=("Add GET /health.",)))

    md = out["comment"]
    assert out["kind"] == "factory"
    assert "- Only add or change files under factory/runner/." in md
    assert "- Do not modify mybudget/ or .github/." in md
    assert "`factory/runner/tests/test_app.py::test_health`" in md
    assert f"Run: `{PYTEST_CMD}`" in section(md, "Test plan")


def test_mixed_locations_use_product_rules_and_ask(tmp_path):
    out = render(tmp_path, spec([
        "mybudget/tests/budget.test.js::sums all expenses",
        "factory/runner/tests/test_app.py::test_health",
    ]))

    assert out["kind"] == "product"
    questions = section(out["comment"], "Questions for Jacob")
    assert "Is this a product task (mybudget/) or a factory task (factory/runner/)?" in questions


def test_models_own_standard_rules_are_dropped_but_task_rules_kept(tmp_path):
    out = render(tmp_path, spec(
        ["mybudget/tests/budget.test.js::sums all expenses"],
        constraints=["Do not use npm packages.", "Do not touch the DOM in budget.js."],
        requirements=["Export sumExpenses from mybudget/js/budget.js; do not read localStorage in it."],
    ))

    md = out["comment"]
    constraints = section(md, "Constraints")
    assert "Do not use npm packages." not in constraints
    assert "- Do not touch the DOM in budget.js." in constraints
    assert "1. Export sumExpenses from mybudget/js/budget.js; do not read localStorage in it." in section(md, "Requirements")


def test_only_config_values_and_render_spec_changed():
    before, after = load(BEFORE), load(WORKFLOW)
    b_nodes, a_nodes = nodes_by_name(before), nodes_by_name(after)
    # Later changes, tested elsewhere: pagination (test_workflow_pagination.py) and the small
    # context, token budget and rule checks (test_workflow_01_context.py).
    assert set(a_nodes) - set(b_nodes) == {"Prompt fits?"}
    assert set(b_nodes) <= set(a_nodes)
    for name in b_nodes:
        if name not in ("Config", "Render spec", "Get issues") + CONTEXT_CHANGE:
            assert a_nodes[name] == b_nodes[name], name
    # Get issues later gained pagination (test_workflow_pagination.py); nothing else changed.
    b_get, a_get = copy.deepcopy(b_nodes["Get issues"]), copy.deepcopy(a_nodes["Get issues"])
    assert b_get["parameters"].pop("options") == {}
    a_get["parameters"].pop("options")
    assert a_get == b_get
    a_conn = {k: v for k, v in after["connections"].items() if k not in ("Spec already posted?", "Prompt fits?")}
    assert a_conn == {k: v for k, v in before["connections"].items() if k != "Spec already posted?"}
    for key in set(before) | set(after):
        if key not in ("nodes", "connections"):
            assert after.get(key) == before.get(key), key

    b_cfg, a_cfg = config(before), config(after)
    assert {k for k in b_cfg if b_cfg[k] != a_cfg[k]} - OPERATIONAL_CONFIG == CHANGED_CONFIG
    assert a_cfg["test_cmd_product"] == NODE_CMD
    assert a_cfg["test_cmd_factory"] == PYTEST_CMD

    b_render, a_render = copy.deepcopy(b_nodes["Render spec"]), copy.deepcopy(a_nodes["Render spec"])
    b_render["parameters"].pop("jsCode"), a_render["parameters"].pop("jsCode")
    assert a_render == b_render
