"""Workflow 01: small context, token budget and rule checks (num_ctx 8192).

The JavaScript of the Code nodes is run with `node` through a harness that stands in for
n8n's `$input`, `$runIndex` and `$()`. The comments are the real thread of #107, where
revision 3 needed 7898 prompt tokens + 1933 answer tokens on its retry, more than num_ctx.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
REPO = TESTS.parents[2]
WORKFLOW = REPO / "factory" / "n8n" / "workflows" / "01-refine.json"
PROMPT = REPO / "factory" / "prompts" / "refine-system.md"
SCHEMA = REPO / "factory" / "prompts" / "refine-schema.json"
COMMENTS = json.loads((TESTS / "fixtures" / "refine-107-comments.json").read_text(encoding="utf-8"))
ISSUE = json.loads((TESTS / "fixtures" / "refine-107-issue.json").read_text(encoding="utf-8"))
HUMAN = "KINGINTHECASTLE123"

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


def workflow():
    return json.loads(WORKFLOW.read_text(encoding="utf-8"))


def nodes():
    return {n["name"]: n for n in workflow()["nodes"]}


def config():
    out = {}
    for a in nodes()["Config"]["parameters"]["assignments"]["assignments"]:
        out[a["name"]] = json.loads(a["value"]) if a["type"] == "array" else a["value"]
    return out


def run(tmp_path, node, data):
    if shutil.which("node") is None:
        pytest.fail("node is not installed")
    script = tmp_path / "node.js"
    script.write_text(HARNESS % nodes()[node]["parameters"]["jsCode"], encoding="utf-8")
    inp = tmp_path / "data.json"
    inp.write_text(json.dumps(data), encoding="utf-8")
    proc = subprocess.run(["node", str(script), str(inp)], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return [i["json"] for i in json.loads(proc.stdout)]


def issue(number, state="open", labels=(), reason=None, title=None):
    return {"number": number, "title": title or f"Issue {number}", "body": "", "state": state,
            "state_reason": reason, "user": {"login": HUMAN}, "labels": [{"name": n} for n in labels]}


# ---------- Classify issues: which issues the model sees ----------

def test_model_sees_open_and_relevant_closed_issues_but_dependencies_see_all(tmp_path):
    issues = [
        issue(4, "closed", reason="not_planned", title="Tournament data model"),
        issue(21, "closed", labels=["carcost", "Done"], reason="completed", title="Car data model"),
        issue(96, "closed", labels=["Done"], reason="completed", title="Register income"),
        issue(107, labels=["Refining"], title="Monthly budget and dashboard"),
        issue(109, labels=["Ready for approval"], title="Chart of spending by category"),
    ]
    out = run(tmp_path, "Classify issues", {"Config": config(), "input": issues})
    b = next(o for o in out if o["branch"] == "B")

    assert b["number"] == 107
    assert b["issue_list"].splitlines() == [
        "#96 Register income (closed)",
        "#107 Monthly budget and dashboard (Refining)",
        "#109 Chart of spending by category (Ready for approval)",
    ]
    assert b["issue_list_open"].splitlines() == [
        "#107 Monthly budget and dashboard (Refining)",
        "#109 Chart of spending by category (Ready for approval)",
    ]
    assert [k["number"] for k in b["known"]] == [4, 21, 96, 107, 109]


# ---------- Build request: latest spec as JSON, feedback, token budget ----------

def build(tmp_path, comments, body=None, issue_list="#107 Monthly budget and dashboard (Refining)", open_list=None):
    data = {
        "Config": config(),
        "Classify issues": [{"branch": "B", "number": 107, "title": ISSUE["title"], "body": body if body is not None else ISSUE["body"],
                             "issue_list": issue_list, "issue_list_open": open_list if open_list is not None else issue_list,
                             "known": []}],
        "Get comments (B)": comments,
        "Get system prompt": {"data": PROMPT.read_text(encoding="utf-8")},
        "Get schema": {"data": SCHEMA.read_text(encoding="utf-8")},
    }
    return run(tmp_path, "Build request", data)[0]


def user_text(req):
    return req["body"]["messages"][1]["content"]


def latest_spec(req):
    text = user_text(req)
    return json.loads(text.split("LATEST SPEC (revision 2, as JSON):\n", 1)[1].split("\n", 1)[0])


def test_revision_3_gets_only_the_latest_spec_as_json_and_both_comments(tmp_path):
    req = build(tmp_path, COMMENTS[:4])  # spec 1, Jacob, spec 2, Jacob: the input of revision 3
    text = user_text(req)

    assert req["rev"] == 3
    assert req["resume"] is False
    assert "<!-- smedjen:spec" not in text  # no rendered Markdown, no old spec
    spec = latest_spec(req)
    assert spec["title"] == "Monthly budget and dashboard"
    assert len(spec["unit_checks"]) == 14 and len(spec["manual_check"]) == 1
    assert spec["unit_checks"][0]["test_file"] == "mybudget/tests/budget.test.js"
    assert spec["unit_checks"][0]["test_name"] == "budget is saved with the correct month as the key"
    assert spec["out_of_scope"][-1] == "Deleting a budget"
    assert spec["constraints"] == []  # the standard constraints are n8n's, not sent back
    assert spec["questions"] == []
    assert spec["size"] == "M"

    earlier = text.split("EARLIER FEEDBACK FROM JACOB", 1)[1].split("NEW FEEDBACK FROM JACOB", 1)[0]
    new = text.split("NEW FEEDBACK FROM JACOB (apply every point):\n", 1)[1].split("OPEN AND CLOSED ISSUES", 1)[0]
    assert "Remove AC15 to AC20" in earlier
    assert "Almost there" not in earlier
    assert "Almost there. Please change only this" in new


def test_the_context_now_fits_with_room_for_the_answer(tmp_path):
    req = build(tmp_path, COMMENTS[:4])
    assert req["body"]["options"]["num_ctx"] == 8192
    assert req["budget"] == 5500
    assert req["tooBig"] is False and req["trimmed"] == []
    assert req["estTokens"] <= 5500
    # Same thread as Ollama counted 5955 prompt tokens for (4 chars/token is the real ratio)
    assert len(user_text(req)) + len(req["body"]["messages"][0]["content"]) < 4 * 4000


def test_first_revision_has_no_spec_and_no_feedback(tmp_path):
    text = user_text(build(tmp_path, []))
    assert "LATEST SPEC (revision 0, as JSON):\n(none yet)" in text
    assert "NEW FEEDBACK FROM JACOB (apply every point):\n(none)" in text


def test_closed_issues_go_first_when_the_prompt_is_too_large(tmp_path):
    long_list = "\n".join(f"#{n} A closed issue with a long title number {n} (closed)" for n in range(1, 400))
    req = build(tmp_path, COMMENTS[:4], issue_list=long_list, open_list="#107 Monthly budget and dashboard (Refining)")
    assert req["trimmed"] == ["closed issues"]
    assert req["tooBig"] is False
    assert "A closed issue with a long title" not in user_text(req)
    assert "Remove AC15 to AC20" in user_text(req)


def test_earlier_feedback_goes_next(tmp_path):
    comments = [dict(c) for c in COMMENTS[:4]]
    comments[1]["body"] = comments[1]["body"] + "\n" + "Extra detail. " * 900
    req = build(tmp_path, comments)
    assert req["trimmed"] == ["closed issues", "earlier feedback"]
    assert "(left out to fit the context)" in user_text(req)
    assert "Almost there. Please change only this" in user_text(req)


def test_a_prompt_that_cannot_fit_is_not_sent(tmp_path):
    req = build(tmp_path, COMMENTS[:4], body="A very long rough task. " * 1200)
    assert req["tooBig"] is True
    assert "too large for the model's context" in req["error"]


def test_prompt_fits_node_routes_a_too_large_prompt_to_the_failure_notice():
    wf = workflow()
    n = {x["name"]: x for x in wf["nodes"]}["Prompt fits?"]
    assert n["parameters"]["conditions"]["conditions"][0]["leftValue"] == "={{ !$json.tooBig }}"
    c = wf["connections"]
    assert c["Spec already posted?"]["main"][1] == [{"node": "Prompt fits?", "type": "main", "index": 0}]
    assert c["Prompt fits?"]["main"][0][0]["node"] == "Ollama chat"
    assert c["Prompt fits?"]["main"][1][0]["node"] == "Notice not posted yet?"


# ---------- Parse spec: schema v2 and rule checks ----------

def unit(name, call="loadBudget(storage)", file="mybudget/tests/budget.test.js"):
    return {"test_file": file, "test_name": name, "given": "a storage with a budget", "call": call, "expect": "the budget"}


def answer(units, manual=(), feedback=(), **extra):
    spec = {"applied_feedback": list(feedback), "title": "t", "goal": "g", "why": "w", "context": "c",
            "requirements": ["r"], "constraints": [], "unit_checks": list(units),
            "manual_check": [{"action": m, "expect": "it shows"} for m in manual],
            "test_plan": "p", "depends_on": [], "out_of_scope": [], "questions": [], "size": "S", "advice": "a"}
    spec.update(extra)
    return {"message": {"content": json.dumps(spec)}, "prompt_eval_count": 3500, "eval_count": 1200}


def parse(tmp_path, resp, run_index=0, has_feedback=False):
    return run(tmp_path, "Parse spec", {"input": resp, "runIndex": run_index, "Build request": {"hasFeedback": has_feedback}})[0]


def test_a_clean_spec_passes_and_becomes_acceptance_criteria(tmp_path):
    out = parse(tmp_path, answer([unit("a"), unit("b", call="`saveBudget(storage, '2026-12', 3000)`")], manual=["open Dashboard"]))
    assert out["ok"] is True and out["warnings"] == []
    assert out["tokens"] == {"in": 3500, "out": 1200}
    acs = out["spec"]["acceptance_criteria"]
    assert [a["id"] for a in acs] == ["AC1", "AC2", "AC3"]
    assert acs[0]["check"] == "mybudget/tests/budget.test.js::a"
    assert acs[1]["when"] == "`saveBudget(storage, '2026-12', 3000)`"
    assert acs[2]["check"] == "manual: in the browser" and acs[2]["when"] == "open Dashboard"


@pytest.mark.parametrize("units, manual, reason", [
    ([unit(f"t{i}") for i in range(8)], [], "8 unit checks; use at most 7"),
    ([unit("a")], ["one", "two"], "2 manual checks; at most one is allowed"),
    ([unit("a", call="the budget is loaded")], [], '"call" must be a function call such as loadIncomes(storage), not: the budget is loaded'),
    ([unit("a", file="mybudget/tests/smoke.test.js")], [], "test_file must be a mybudget/tests/<module>.test.js file (not smoke.test.js): mybudget/tests/smoke.test.js"),
    ([unit("same"), unit("`Same`")], [], "test names are not unique: same"),
])
def test_a_rule_break_gets_a_retry_with_the_reason(tmp_path, units, manual, reason):
    out = parse(tmp_path, answer(units, manual))
    assert out["ok"] is False and out["attempt"] == 1
    assert out["error"] == "rule check: " + reason


def test_new_feedback_must_be_answered_in_applied_feedback(tmp_path):
    out = parse(tmp_path, answer([unit("a")]), has_feedback=True)
    assert out["error"] == "rule check: Jacob gave new feedback but applied_feedback is empty"
    ok = parse(tmp_path, answer([unit("a")], feedback=[{"point": "Remove AC15", "change": "Removed deleting"}]), has_feedback=True)
    assert ok["ok"] is True and ok["spec"]["applied_feedback"][0]["point"] == "Remove AC15"


def test_a_rule_break_on_the_retry_is_posted_with_a_warning(tmp_path):
    out = parse(tmp_path, answer([unit("a")], ["one", "two"]), run_index=1)
    assert out["ok"] is True and out["attempt"] == 2
    assert out["warnings"] == ["2 manual checks; at most one is allowed"]


def test_an_empty_field_still_fails_after_two_attempts(tmp_path):
    resp = answer([{**unit("a"), "call": ""}])
    assert parse(tmp_path, resp)["error"] == "an item in unit_checks has no call"
    out = parse(tmp_path, resp, run_index=1)
    assert out["ok"] is False
    assert out["error"] == "2 attempts failed. Last error: an item in unit_checks has no call"


def test_no_unit_checks_is_a_broken_answer(tmp_path):
    assert parse(tmp_path, answer([]))["error"] == "unit_checks is empty"


# ---------- Build retry and Render spec ----------

def test_the_retry_does_not_send_the_rejected_answer_back(tmp_path):
    req = {"body": {"model": "qwen3:14b", "options": {"num_ctx": 8192},
                    "messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]}}
    out = run(tmp_path, "Build retry", {"Build request": req, "input": {"error": "rule check: x", "content": "{...}"}})[0]
    msgs = out["body"]["messages"]
    assert [m["role"] for m in msgs] == ["system", "user", "user"]
    assert "rule check: x" in msgs[2]["content"]
    assert all(m["content"] != "{...}" for m in msgs)


def test_render_shows_warnings_real_tokens_and_what_was_left_out(tmp_path):
    spec = parse(tmp_path, answer([unit("a")], feedback=[{"point": "Remove deleting", "change": "AC15 removed"}]),
                 has_feedback=True)["spec"]
    data = {
        "Config": config(),
        "Build request": {"number": 107, "rev": 3, "startedAt": 0, "lastCommentId": None, "trimmed": ["closed issues"],
                          "body": {"model": "qwen3:14b", "options": {"num_ctx": 8192}}},
        "Classify issues": [{"branch": "B", "known": [{"number": 107, "state": "Refining"}]}],
        "input": {"spec": spec, "attempt": 2, "warnings": ["9 acceptance criteria; use at most 8"], "tokens": {"in": 3512, "out": 1890}},
    }
    md = run(tmp_path, "Render spec", data)[0]["comment"]
    assert "> ⚠️ **n8n check:** 9 acceptance criteria; use at most 8. Check these points before you approve." in md
    footer = md.splitlines()[-1]
    assert "· tokens 3512 in + 1890 out / 8192 ·" in footer
    assert footer.endswith("· left out to fit: closed issues</sub>")
    assert "### Changes from your feedback\n- Remove deleting → AC15 removed\n" in md
    assert "| AC1 | a storage with a budget | `loadBudget(storage)` | the budget | `mybudget/tests/budget.test.js::a` |" in md


def test_a_rendered_v2_spec_reads_back_as_v2_json_for_the_next_revision(tmp_path):
    spec = parse(tmp_path, answer([unit("a"), unit("b", call="monthSummary(3000, 2500)")], manual=["open Dashboard"]))["spec"]
    data = {
        "Config": config(),
        "Build request": {"number": 107, "rev": 1, "startedAt": 0, "lastCommentId": None, "trimmed": [],
                          "body": {"model": "qwen3:14b", "options": {"num_ctx": 8192}}},
        "Classify issues": [{"branch": "B", "known": [{"number": 107, "state": "Refining"}]}],
        "input": {"spec": spec, "attempt": 1, "warnings": [], "tokens": {"in": 1, "out": 1}},
    }
    md = run(tmp_path, "Render spec", data)[0]["comment"]
    comments = [{"id": 1, "created_at": "2026-12-10T10:00:00Z", "user": {"login": HUMAN}, "body": md},
                {"id": 2, "created_at": "2026-12-10T11:00:00Z", "user": {"login": HUMAN}, "body": "Please rename AC2."}]
    req = build(tmp_path, comments)
    assert req["hasFeedback"] is True
    back = json.loads(user_text(req).split("LATEST SPEC (revision 1, as JSON):\n", 1)[1].split("\n", 1)[0])
    assert back["unit_checks"][1] == {"test_file": "mybudget/tests/budget.test.js", "test_name": "b",
                                      "given": "a storage with a budget", "call": "monthSummary(3000, 2500)", "expect": "the budget"}
    assert back["manual_check"] == [{"action": "open Dashboard", "expect": "it shows"}]
    assert "acceptance_criteria" not in back


def test_failure_notice_uses_the_error_text():
    body = nodes()["Post failure notice"]["parameters"]["jsonBody"]
    assert "'**AI step failed:** ' + $json.error" in body
    assert "after 2 attempts" not in body
