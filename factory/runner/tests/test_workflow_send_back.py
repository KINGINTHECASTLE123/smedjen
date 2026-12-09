"""Send back from Your QA: 02 accepts a board drag from Your QA, and 04 does not end the rebuild.

The JavaScript of 02's `Board drags` and 04's `Decide` is run with `node` through a small
harness that stands in for n8n's `$input` and `$()`.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
WORKFLOWS = REPO / "factory" / "n8n" / "workflows"
HUMAN = "KINGINTHECASTLE123"
STATES = ["Ideas", "Refining", "Ready for approval", "Approved", "Building",
          "Waiting for you", "Your QA", "Stuck", "Done"]
CONFIG = {"owner": HUMAN, "repo": "smedjen", "human_login": HUMAN, "state_labels": STATES}

HARNESS = """
const [input, nodes] = JSON.parse(process.argv[process.argv.length - 1]);
const $input = { all: () => input.map(j => ({ json: j })), first: () => ({ json: input[0] }) };
const $ = (name) => ({ first: () => ({ json: nodes[name][0] }), all: () => nodes[name].map(j => ({ json: j })) });
(async () => {
%s
})().then(items => process.stdout.write(JSON.stringify(items)));
"""

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def code(workflow: str, node: str) -> str:
    wf = json.loads((WORKFLOWS / workflow).read_text(encoding="utf-8"))
    return next(n for n in wf["nodes"] if n["name"] == node)["parameters"]["jsCode"]


def run(workflow: str, node: str, input_items: list, nodes: dict) -> list:
    out = subprocess.run(
        ["node", "-e", HARNESS % code(workflow, node), json.dumps([input_items, nodes])],
        capture_output=True, text=True, check=True,
    )
    return [item["json"] for item in json.loads(out.stdout)]


def card(number: int, label: str, column: str = "Approved") -> dict:
    return {"status": {"name": column}, "content": {
        "number": number, "state": "OPEN", "author": {"login": HUMAN},
        "repository": {"nameWithOwner": f"{HUMAN}/smedjen"},
        "labels": {"nodes": [{"name": label}]},
    }}


def board_drags(*cards) -> list:
    board = {"data": {"user": {"projectV2": {"items": {"nodes": list(cards)}}}}}
    return run("02-start-task.json", "Board drags", [board], {"Config": [CONFIG]})[0]["drags"]


def test_02_drag_from_your_qa_is_accepted():
    assert board_drags(card(91, "Your QA")) == [{"number": 91, "from": "Your QA"}]


def test_02_drags_from_ready_and_stuck_still_work_and_others_are_ignored():
    drags = board_drags(card(1, "Ready for approval"), card(2, "Stuck"),
                        card(3, "Building"), card(4, "Ideas"), card(5, "Your QA", column="Done"))
    assert drags == [{"number": 1, "from": "Ready for approval"}, {"number": 2, "from": "Stuck"}]


def issue(number: int, label: str) -> dict:
    return {"number": number, "state": "open", "user": {"login": HUMAN}, "labels": [{"name": label}]}


def pr(number: int, issue_number: int, body: str, state: str = "open", merged_at=None) -> dict:
    return {"number": number, "state": state, "merged_at": merged_at, "body": body,
            "user": {"login": HUMAN},
            "head": {"ref": f"issue-{issue_number}", "repo": {"full_name": f"{HUMAN}/smedjen"}}}


def decide(issues: list, prs: list) -> list:
    return run("04-track-prs.json", "Decide", prs, {"Config": [CONFIG], "Get issues": issues})


AUTO = "<!-- smedjen:pr issue=91 mode=auto attempt=1 -->\nSummary"
MANUAL = "<!-- smedjen:pr issue=91 mode=manual -->\nSummary"


def test_04_open_auto_pr_does_not_end_a_rebuild():
    assert decide([issue(91, "Building")], [pr(93, 91, AUTO)]) == []


def test_04_open_manual_pr_still_moves_building_to_your_qa():
    out = decide([issue(91, "Building")], [pr(93, 91, MANUAL)])
    assert [(o["number"], o["state"]) for o in out] == [(91, "Your QA")]


def test_04_merged_auto_pr_still_gives_done():
    out = decide([issue(91, "Your QA")], [pr(93, 91, AUTO, state="closed", merged_at="2026-12-09T18:00:00Z")])
    assert [(o["number"], o["state"]) for o in out] == [(91, "Done")]
