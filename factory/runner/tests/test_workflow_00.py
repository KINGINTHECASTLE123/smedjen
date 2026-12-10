"""Workflow 00 (set-state) must return exactly one item.

The last GitHub call (PUT /labels) answers with every label on the issue, and n8n turns
that into one item per label. Callers run their next node once per item, so an issue with
two labels (state + MyBudget) got two "status start" comments. The Result node at the end
runs once and returns one item with issue_number and state.
"""

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
WORKFLOW = json.loads((REPO / "factory" / "n8n" / "workflows" / "00-set-state.json").read_text())
NODES = {n["name"]: n for n in WORKFLOW["nodes"]}
CONNECTIONS = WORKFLOW["connections"]


def targets(name):
    return [e["node"] for out in CONNECTIONS.get(name, {}).get("main", []) for e in out or []]


def test_label_put_feeds_result_node():
    assert targets("Replace state label") == ["Result"]


def test_result_is_last_node():
    assert targets("Result") == []


def test_result_runs_once_and_returns_only_issue_and_state():
    result = NODES["Result"]
    assert result["type"] == "n8n-nodes-base.set"
    assert result.get("executeOnce") is True
    params = result["parameters"]
    assert params["includeOtherFields"] is False
    names = [a["name"] for a in params["assignments"]["assignments"]]
    assert names == ["issue_number", "state"]
    for a in params["assignments"]["assignments"]:
        assert "$('When called by another workflow').first()" in a["value"]
