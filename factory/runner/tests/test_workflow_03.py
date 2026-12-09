"""Workflow 03 (#72): Prepare shows the runner's check, and flagged jobs get the Flagged label.

Prepare's JavaScript is run with `node` through a small harness that stands in for
n8n's `$input` and `$()`. The workflow JSON is compared with a copy taken before #72
(fixtures/03-before.json) so the change stays limited to Prepare and the two new nodes.
"""

import copy
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
WORKFLOW = REPO / "factory" / "n8n" / "workflows" / "03-collect-results.json"
BEFORE = Path(__file__).resolve().parent / "fixtures" / "03-before.json"

NEW_NODES = {"Flagged?", "Add Flagged label"}
UNCHANGED_NODES = [
    "Overview", "Every minute", "Config", "Get finished jobs", "Runner offline", "Status?",
    "Find open PR", "PR exists?", "Comment on PR", "Create PR", "Post result comment",
    "Ack job", "Set state", "Get Building issues", "Get comments (W)", "Auto-started?",
    "Get job", "Runner offline (W)", "Check job", "Needs comment?", "Post watchdog comment",
    "Set state (W)",
]
UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")

HARNESS = """
const jobs = JSON.parse(process.argv[2]);
const $input = { all: () => jobs.map(j => ({ json: j })) };
const $ = (name) => ({ first: () => ({ json: { owner: 'KINGINTHECASTLE123', repo: 'smedjen' } }) });
(async () => {
%s
})().then(items => process.stdout.write(JSON.stringify(items)));
"""

FLAGGED_JOB = {
    "issue": 70, "attempt": 1, "status": "done", "title": "T", "summary": "S",
    "tests_passed": False, "agent_tests_passed": True, "test_summary": "1 failed, 2 passed",
    "flags": ["tests failed in the runner", "changed existing test: carcost/tests/test_a.py"],
    "started_at": "2026-12-09T10:00:00+00:00", "finished_at": "2026-12-09T10:01:30+00:00",
    "agent_turns": 17, "agent_cost_usd": 0.69,
}

FLAGGED_PR_BODY = """<!-- smedjen:pr issue=70 mode=auto attempt=1 -->
S

**Flagged for review**
- tests failed in the runner
- changed existing test: carcost/tests/test_a.py

⚠️ **Warning:** the agent changed existing tests or `.github/`. It may have made the tests pass by changing the tests. Check these files before you merge.

Agent status: done · tests (runner): failed (1 failed, 2 passed) · tests (agent): passed · 1.5 min · 17 turns · 0.69 USD · Basic B (runner, attempt 1)

Closes #70"""


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def nodes_by_name(wf):
    return {n["name"]: n for n in wf["nodes"]}


def run_prepare(tmp_path, *jobs):
    if shutil.which("node") is None:
        pytest.fail("node is not installed")
    code = nodes_by_name(load(WORKFLOW))["Prepare"]["parameters"]["jsCode"]
    script = tmp_path / "prepare.js"
    script.write_text(HARNESS % code, encoding="utf-8")
    proc = subprocess.run(["node", str(script), json.dumps(list(jobs))],
                          capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return [item["json"] for item in json.loads(proc.stdout)]


def test_prepare_flagged_job(tmp_path):
    [out] = run_prepare(tmp_path, FLAGGED_JOB)
    assert out["pr_body"] == FLAGGED_PR_BODY
    assert out["flagged"] is True
    # A retry on an open PR gets the same Flagged block and facts.
    assert out["pr_comment"].endswith(
        "S\n\n**Flagged for review**\n- tests failed in the runner\n"
        "- changed existing test: carcost/tests/test_a.py\n\n"
        "⚠️ **Warning:** the agent changed existing tests or `.github/`. It may have made the tests pass "
        "by changing the tests. Check these files before you merge.\n\n"
        "tests (runner): failed (1 failed, 2 passed) · tests (agent): passed · 1.5 min · "
        "17 turns · 0.69 USD · Basic B (runner, attempt 1)")


def test_prepare_verified_job_without_flags(tmp_path):
    job = dict(FLAGGED_JOB, tests_passed=True, test_summary="3 passed in 0.10s", flags=[])
    [out] = run_prepare(tmp_path, job)
    assert "Flagged" not in out["pr_body"]
    assert "Flagged" not in out["pr_comment"]
    facts = [line for line in out["pr_body"].split("\n") if line.startswith("Agent status:")]
    assert len(facts) == 1
    assert facts[0].startswith(
        "Agent status: done · tests (runner): passed (3 passed in 0.10s) · tests (agent): passed ·")
    assert out["flagged"] is False


def test_prepare_old_job_unchanged(tmp_path):
    job = {k: v for k, v in FLAGGED_JOB.items()
           if k not in ("agent_tests_passed", "test_summary", "flags")}
    job["tests_passed"] = True
    [out] = run_prepare(tmp_path, job)
    assert out["pr_body"] == (
        "<!-- smedjen:pr issue=70 mode=auto attempt=1 -->\nS\n\n"
        "Agent status: done · tests (agent): passed · 1.5 min · 17 turns · 0.69 USD · "
        "Basic B (runner, attempt 1)\n\nCloses #70")
    assert out["pr_comment"] == (
        "<!-- smedjen:status pr-update attempt=1 -->\n**New run pushed to `issue-70`** (attempt 1).\n\nS\n\n"
        "tests (agent): passed · 1.5 min · 17 turns · 0.69 USD · Basic B (runner, attempt 1)")
    assert out["flagged"] is False
    # flags: null counts as an old job too.
    [out_null] = run_prepare(tmp_path, dict(job, flags=None))
    assert out_null["pr_body"] == out["pr_body"]
    assert out_null["flagged"] is False


def test_flagged_nodes_wired():
    wf = load(WORKFLOW)
    nodes = nodes_by_name(wf)
    conns = wf["connections"]

    assert conns["Set state"]["main"][0] == [{"node": "Flagged?", "type": "main", "index": 0}]
    true_branch = conns["Flagged?"]["main"][0]
    assert true_branch == [{"node": "Add Flagged label", "type": "main", "index": 0}]
    false_branch = conns["Flagged?"]["main"][1] if len(conns["Flagged?"]["main"]) > 1 else []
    assert false_branch == []

    cond = nodes["Flagged?"]["parameters"]["conditions"]["conditions"]
    assert nodes["Flagged?"]["type"] == "n8n-nodes-base.if"
    assert len(cond) == 1
    assert cond[0]["leftValue"] == "={{ $('Prepare').item.json.flagged }}"
    assert cond[0]["operator"]["type"] == "boolean"
    assert cond[0]["operator"]["operation"] == "true"

    label = nodes["Add Flagged label"]
    create_pr = nodes["Create PR"]
    params = label["parameters"]
    assert label["type"] == "n8n-nodes-base.httpRequest"
    assert params["method"] == "POST"
    assert re.fullmatch(r"=https://api\.github\.com/repos/.+/issues/\{\{.+\}\}/labels", params["url"])
    assert "'Flagged'" in params["jsonBody"] or '"Flagged"' in params["jsonBody"]
    assert label["credentials"]["githubApi"]["id"] == create_pr["credentials"]["githubApi"]["id"]
    assert params["headerParameters"] == create_pr["parameters"]["headerParameters"]
    assert params["authentication"] == create_pr["parameters"]["authentication"]
    assert params["nodeCredentialType"] == create_pr["parameters"]["nodeCredentialType"]

    for name in NEW_NODES:
        assert UUID4.match(nodes[name]["id"]), name
    ids = [n["id"] for n in wf["nodes"]]
    assert len(ids) == len(set(ids))


def test_other_nodes_unchanged():
    before, after = load(BEFORE), load(WORKFLOW)
    b_nodes, a_nodes = nodes_by_name(before), nodes_by_name(after)

    assert set(b_nodes) == set(UNCHANGED_NODES) | {"Prepare"}
    assert set(a_nodes) == set(b_nodes) | NEW_NODES

    for name in UNCHANGED_NODES:
        assert a_nodes[name] == b_nodes[name], name

    b_prep, a_prep = copy.deepcopy(b_nodes["Prepare"]), copy.deepcopy(a_nodes["Prepare"])
    del b_prep["parameters"]["jsCode"], a_prep["parameters"]["jsCode"]
    assert a_prep == b_prep

    a_conns = copy.deepcopy(after["connections"])
    assert a_conns.pop("Flagged?")
    assert a_conns.pop("Set state") == {"main": [[{"node": "Flagged?", "type": "main", "index": 0}]]}
    assert "Set state" not in before["connections"]
    assert a_conns == before["connections"]

    for key in set(before) | set(after):
        if key not in ("nodes", "connections"):
            assert after.get(key) == before.get(key), key


def test_prepare_warning_only_when_tests_or_github_changed(tmp_path):
    """The assignment's warning: shown for a changed test or .github/, not for other flags."""
    warning = "It may have made the tests pass by changing the tests."
    github = dict(FLAGGED_JOB, tests_passed=True, flags=["changed .github: .github/workflows/ci.yml"])
    only_failed = dict(FLAGGED_JOB, flags=["tests failed in the runner"])
    [out_github, out_failed] = run_prepare(tmp_path, github, only_failed)
    assert warning in out_github["pr_body"] and warning in out_github["pr_comment"]
    assert warning not in out_failed["pr_body"]
    assert out_failed["flagged"] is True
