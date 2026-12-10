"""Workflow 01: small context, token budget and rule checks (num_ctx 8192, schema v3).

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
        issue(107, labels=["MyBudget", "Refining"], title="Monthly budget and dashboard"),
        issue(109, labels=["MyBudget", "Ready for approval"], title="Chart of spending by category"),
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


# ---------- Scope: only MyBudget issues are worked on ----------

def classify(tmp_path, issues):
    return run(tmp_path, "Classify issues", {"Config": config(), "input": issues})


def test_the_scope_label_is_mybudget():
    assert config()["scope_label"] == "MyBudget"


@pytest.mark.parametrize("state, branch", [("Ideas", "A"), ("Refining", "B"), ("Ready for approval", "C"), ("Waiting for you", "D")])
def test_a_mybudget_issue_enters_every_branch(tmp_path, state, branch):
    out = classify(tmp_path, [issue(110, labels=["MyBudget", state])])
    assert [(o["branch"], o["number"]) for o in out] == [(branch, 110)]


@pytest.mark.parametrize("state", ["Ideas", "Refining", "Ready for approval", "Waiting for you"])
def test_an_issue_without_the_scope_label_is_ignored(tmp_path, state):
    assert classify(tmp_path, [issue(110, labels=[state])]) == []


def test_a_factory_issue_never_enters_refinement_even_before_an_older_mybudget_one(tmp_path):
    issues = [issue(111, labels=["Ideas"], title="Runner: retry a failed push"),
              issue(112, labels=["Refining"], title="03: show the runner log"),
              issue(113, labels=["MyBudget", "Ideas"], title="Export the month as CSV"),
              issue(114, labels=["MyBudget", "Refining"], title="Edit an expense")]
    out = classify(tmp_path, issues)
    assert [(o["branch"], o["number"]) for o in out] == [("A", 113), ("B", 114)]


def test_only_issues_cannot_pull_a_factory_issue_into_scope(tmp_path):
    cfg = {**config(), "only_issues": "111"}
    out = run(tmp_path, "Classify issues", {"Config": cfg, "input": [issue(111, labels=["Ideas"])]})
    assert out == []


def test_an_out_of_scope_issue_gets_no_label_change_from_a_reply(tmp_path):
    """A factory issue in Ready for approval with a newer comment from Jacob stays where it is."""
    issues = [issue(111, labels=["Ready for approval"]), issue(107, labels=["MyBudget", "Ready for approval"])]
    targets = classify(tmp_path, issues)
    comment = lambda n, cid, at, body: {"id": cid, "issue_url": f"https://api.github.com/repos/x/y/issues/{n}",
                                        "created_at": at, "user": {"login": HUMAN}, "body": body}
    thread = [comment(n, n * 10 + k, at, body) for n in (111, 107) for k, (at, body) in enumerate([
        ("2026-12-10T10:00:00Z", "<!-- smedjen:spec rev=1 depends= size=S kind=product -->\n## Spec"),
        ("2026-12-10T11:00:00Z", "Please change AC1.")])]
    out = run(tmp_path, "Find new replies", {"Config": config(), "Classify issues": targets, "input": thread})
    assert out == [{"issue_number": 107, "state": "Refining"}]


def test_every_label_change_in_01_comes_after_classify_issues():
    """The scope filter is in Classify issues; every Set state node is downstream of it."""
    wf = workflow()
    conn = wf["connections"]
    seen, todo = set(), ["Classify issues"]
    while todo:
        n = todo.pop()
        for outs in conn.get(n, {}).get("main", []):
            for e in outs or []:
                if e["node"] not in seen:
                    seen.add(e["node"]); todo.append(e["node"])
    setters = [n["name"] for n in wf["nodes"] if n["name"].startswith("Set state")]
    assert setters and all(s in seen for s in setters)
    upstream = {"Every 2 minutes", "Config", "Get issues"}
    assert {n for n in conn if n not in seen and n != "Classify issues"} == upstream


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
    # Revision 2 was rendered before schema v3: its test paths read back as "test", no paths kept
    acs = spec["acceptance_criteria"]
    assert [a["check"] for a in acs] == ["test"] * 14 + ["manual"]
    assert set(acs[0]) == {"given", "when", "then", "check"}
    assert "unit_checks" not in spec and "test_plan" not in spec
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


def test_a_prompt_and_schema_from_before_v3_are_not_sent(tmp_path):
    data = {
        "Config": config(),
        "Classify issues": [{"branch": "B", "number": 107, "title": ISSUE["title"], "body": ISSUE["body"],
                             "issue_list": "#107 x (Refining)", "issue_list_open": "#107 x (Refining)", "known": []}],
        "Get comments (B)": [],
        "Get system prompt": {"data": "old prompt"},
        "Get schema": {"data": json.dumps({"type": "object", "properties": {"unit_checks": {"type": "array"}}})},
    }
    req = run(tmp_path, "Build request", data)[0]
    assert req["tooBig"] is False
    assert 'do not match workflow 01 (schema v3 with acceptance_criteria)' in req["error"]


def test_the_v3_prompt_names_no_implementation_details():
    text = PROMPT.read_text(encoding="utf-8")
    assert "WHAT and WHY, not HOW" in text
    for word in ("income.js", "loadIncomes", "unit_checks", "test_plan", "storage object", "SOURCE POINTS"):
        assert word not in text, word
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    assert schema["properties"]["acceptance_criteria"]["items"]["properties"]["check"]["enum"] == ["test", "manual"]
    assert "maxItems" not in schema["properties"]["acceptance_criteria"]  # Jacob's feedback may ask for more
    assert "At most 7 \"test\" and 3 \"manual\"" in text
    assert "Never\n   use \"manual\" because you are unsure how to test something" in text


def test_prompt_fits_node_routes_a_too_large_prompt_to_the_failure_notice():
    wf = workflow()
    n = {x["name"]: x for x in wf["nodes"]}["Prompt fits?"]
    # Any error from Build request (too large, or prompt/schema not v3) stops before Ollama
    assert n["parameters"]["conditions"]["conditions"][0]["leftValue"] == "={{ !$json.error }}"
    c = wf["connections"]
    assert c["Spec already posted?"]["main"][1] == [{"node": "Prompt fits?", "type": "main", "index": 0}]
    assert c["Prompt fits?"]["main"][0][0]["node"] == "Ollama chat"
    assert c["Prompt fits?"]["main"][1][0]["node"] == "Notice not posted yet?"


# ---------- Parse spec: schema v3 and the two rule checks ----------

def crit(then="the budget is shown", check="test", when="Jacob saves 3000 kr for 2026-12"):
    return {"given": "no budget for 2026-12", "when": when, "then": then, "check": check}


def answer(acs, feedback=(), **extra):
    spec = {"applied_feedback": list(feedback), "title": "t", "goal": "g", "why": "w", "context": "c",
            "requirements": ["r"], "acceptance_criteria": list(acs), "constraints": [], "out_of_scope": [],
            "questions": [], "depends_on": [], "size": "S", "advice": "a"}
    spec.update(extra)
    return {"message": {"content": json.dumps(spec)}, "prompt_eval_count": 3500, "eval_count": 1200}


def parse(tmp_path, resp, run_index=0, has_feedback=False, feedback_given=None):
    req = {"hasFeedback": has_feedback, "feedbackGiven": has_feedback if feedback_given is None else feedback_given}
    return run(tmp_path, "Parse spec", {"input": resp, "runIndex": run_index, "Build request": req})[0]


def test_a_clean_spec_passes_with_the_manual_criterion_last(tmp_path):
    out = parse(tmp_path, answer([crit("the page shows it", "manual"), crit("a"), crit("b")]))
    assert out["ok"] is True and out["warnings"] == []
    assert out["tokens"] == {"in": 3500, "out": 1200}
    acs = out["spec"]["acceptance_criteria"]
    assert [(a["id"], a["check"]) for a in acs] == [("AC1", "test"), ("AC2", "test"), ("AC3", "manual")]
    assert acs[2]["then"] == "the page shows it"


def test_criteria_in_plain_words_need_no_function_call(tmp_path):
    """A #85-style layout task: no function, no test file, nothing about implementation."""
    out = parse(tmp_path, answer([crit("the sidebar lists Dashboard, Indtægter, Udgifter and Kategorier", "manual",
                                       when="Jacob opens MyBudget")]))
    assert out["ok"] is True and out["warnings"] == []


@pytest.mark.parametrize("tests, manual, note", [
    (8, 0, "8 automatic criteria (the standard limit is 7)"),
    (1, 4, "4 manual criteria (the standard limit is 3)"),
])
def test_above_the_limit_is_a_warning_not_a_rejection(tmp_path, tests, manual, note):
    acs = [crit(f"t{i}") for i in range(tests)] + [crit(f"m{i}", "manual") for i in range(manual)]
    out = parse(tmp_path, answer(acs))
    assert out["ok"] is True and out["attempt"] == 1  # no retry
    assert len(out["spec"]["acceptance_criteria"]) == tests + manual
    assert out["warnings"] == [note]


def test_seven_automatic_and_three_manual_is_within_the_limit(tmp_path):
    acs = [crit(f"t{i}") for i in range(7)] + [crit(f"m{i}", "manual") for i in range(3)]
    out = parse(tmp_path, answer(acs))
    assert out["ok"] is True and out["warnings"] == []


def test_the_limit_is_an_upper_limit_not_a_target(tmp_path):
    assert parse(tmp_path, answer([crit("only one")]))["ok"] is True


def test_above_the_limit_after_jacobs_feedback_is_kept_with_a_note(tmp_path):
    acs = [crit(f"t{i}") for i in range(9)]
    out = parse(tmp_path, answer(acs, feedback=[{"point": "Add AC8 and AC9", "change": "Added"}]), has_feedback=True)
    assert out["ok"] is True and out["attempt"] == 1  # no retry that could drop what he asked for
    assert len(out["spec"]["acceptance_criteria"]) == 9
    assert out["warnings"] == ["9 automatic criteria (the standard limit is 7). Fine if your feedback asked for it"]


def test_new_feedback_must_be_answered_in_applied_feedback(tmp_path):
    out = parse(tmp_path, answer([crit()]), has_feedback=True)
    assert out["error"] == "rule check: Jacob gave new feedback but applied_feedback is empty"
    ok = parse(tmp_path, answer([crit()], feedback=[{"point": "Remove AC15", "change": "Removed deleting"}]), has_feedback=True)
    assert ok["ok"] is True and ok["spec"]["applied_feedback"][0]["point"] == "Remove AC15"


def test_unanswered_feedback_on_the_retry_is_posted_with_a_warning(tmp_path):
    out = parse(tmp_path, answer([crit()]), run_index=1, has_feedback=True)
    assert out["ok"] is True and out["attempt"] == 2
    assert out["warnings"] == ["Jacob gave new feedback but applied_feedback is empty"]


def test_an_empty_field_still_fails_after_two_attempts(tmp_path):
    resp = answer([{**crit(), "then": ""}])
    assert parse(tmp_path, resp)["error"] == "an item in acceptance_criteria has no then"
    out = parse(tmp_path, resp, run_index=1)
    assert out["ok"] is False
    assert out["error"] == "2 attempts failed. Last error: an item in acceptance_criteria has no then"


@pytest.mark.parametrize("acs, error", [
    ([], "acceptance_criteria is empty"),
    ([{**crit(), "check": "unit"}], 'check must be "test" or "manual"'),
])
def test_broken_criteria_are_a_broken_answer(tmp_path, acs, error):
    assert parse(tmp_path, answer(acs))["error"] == error


def test_implementation_details_are_not_checked_any_more(tmp_path):
    """No function-call regex, test file or unique test name rule: those are the coding agent's."""
    code = nodes()["Parse spec"]["parameters"]["jsCode"]
    for gone in ("must be a function call", "test_file", "not unique", "covers", "not_covered"):
        assert gone not in code, gone


# ---------- Build retry and Render spec ----------

def test_the_retry_does_not_send_the_rejected_answer_back(tmp_path):
    req = {"body": {"model": "qwen3:14b", "options": {"num_ctx": 8192},
                    "messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]}}
    out = run(tmp_path, "Build retry", {"Build request": req, "input": {"error": "rule check: x", "content": "{...}"}})[0]
    msgs = out["body"]["messages"]
    assert [m["role"] for m in msgs] == ["system", "user", "user"]
    assert "rule check: x" in msgs[2]["content"]
    assert all(m["content"] != "{...}" for m in msgs)


def render_md(tmp_path, spec, rev=1, warnings=(), trimmed=(), attempt=1):
    data = {
        "Config": config(),
        "Build request": {"number": 107, "rev": rev, "startedAt": 0, "lastCommentId": None, "trimmed": list(trimmed),
                          "body": {"model": "qwen3:14b", "options": {"num_ctx": 8192}}},
        "Classify issues": [{"branch": "B", "known": [{"number": 107, "state": "Refining"}]}],
        "input": {"spec": spec, "attempt": attempt, "warnings": list(warnings), "tokens": {"in": 3512, "out": 1890}},
    }
    return run(tmp_path, "Render spec", data)[0]["comment"]


def test_render_shows_warnings_real_tokens_and_what_was_left_out(tmp_path):
    spec = parse(tmp_path, answer([crit()], feedback=[{"point": "Remove deleting", "change": "AC15 removed"}]),
                 has_feedback=True)["spec"]
    md = render_md(tmp_path, spec, rev=3, warnings=["9 automatic criteria"], trimmed=["closed issues"], attempt=2)
    assert "> ⚠️ **n8n check:** 9 automatic criteria. Check these points before you approve." in md
    footer = md.splitlines()[-1]
    assert "· tokens 3512 in + 1890 out / 8192 ·" in footer
    assert footer.endswith("· left out to fit: closed issues</sub>")
    assert "### Changes from your feedback\n- Remove deleting → AC15 removed\n" in md
    assert "| AC1 | no budget for 2026-12 | Jacob saves 3000 kr for 2026-12 | the budget is shown | Automatic test |" in md


def test_a_rendered_v3_spec_reads_back_as_v3_json_for_the_next_revision(tmp_path):
    a = answer([crit("a"), crit("b"), crit("the page shows it", "manual")],
               constraints=["Keep the existing income data."], out_of_scope=["Deleting a budget"],
               questions=["Which currency?"], size="M", advice="Split if it grows.")
    spec = parse(tmp_path, a)["spec"]
    md = render_md(tmp_path, spec)
    comments = [{"id": 1, "created_at": "2026-12-10T10:00:00Z", "user": {"login": HUMAN}, "body": md},
                {"id": 2, "created_at": "2026-12-10T11:00:00Z", "user": {"login": HUMAN}, "body": "Please rename AC2."}]
    req = build(tmp_path, comments)
    assert req["hasFeedback"] is True and req["feedbackGiven"] is True
    back = json.loads(user_text(req).split("LATEST SPEC (revision 1, as JSON):\n", 1)[1].split("\n", 1)[0])
    assert back == {"title": "t", "goal": "g", "why": "w", "context": "c", "requirements": ["r"],
                    "acceptance_criteria": [
                        {"given": "no budget for 2026-12", "when": "Jacob saves 3000 kr for 2026-12", "then": "a", "check": "test"},
                        {"given": "no budget for 2026-12", "when": "Jacob saves 3000 kr for 2026-12", "then": "b", "check": "test"},
                        {"given": "no budget for 2026-12", "when": "Jacob saves 3000 kr for 2026-12", "then": "the page shows it", "check": "manual"}],
                    "constraints": ["Keep the existing income data."], "out_of_scope": ["Deleting a budget"],
                    "questions": ["Which currency?"], "depends_on": [], "size": "M", "advice": "Split if it grows."}


def test_dependencies_survive_a_revision(tmp_path):
    """depends_on is written into the marker by Render spec and read back by Build request."""
    spec = parse(tmp_path, answer([crit()], depends_on=[96, 102, 107]))["spec"]
    data = {
        "Config": config(),
        "Build request": {"number": 109, "rev": 1, "startedAt": 0, "lastCommentId": None, "trimmed": [],
                          "body": {"model": "qwen3:14b", "options": {"num_ctx": 8192}}},
        "Classify issues": [{"branch": "B", "known": [{"number": 96, "state": "closed"}, {"number": 102, "state": "closed"},
                                                      {"number": 107, "state": "Ready for approval"},
                                                      {"number": 109, "state": "Refining"}]}],
        "input": {"spec": spec, "attempt": 1, "warnings": [], "tokens": {"in": 1, "out": 1}},
    }
    md = run(tmp_path, "Render spec", data)[0]["comment"]
    assert md.splitlines()[0] == "<!-- smedjen:spec rev=1 depends=96,102,107 size=S kind=product -->"
    comments = [{"id": 1, "created_at": "2026-12-10T10:00:00Z", "user": {"login": HUMAN}, "body": md},
                {"id": 2, "created_at": "2026-12-10T11:00:00Z", "user": {"login": HUMAN}, "body": "Please rename AC1."}]
    back = latest_spec_of(build(tmp_path, comments), 1)
    assert back["depends_on"] == [96, 102, 107]


def test_dependencies_are_read_from_an_old_v2_spec_too(tmp_path):
    back = latest_spec(build(tmp_path, COMMENTS[:4]))
    assert back["depends_on"] == [85, 96, 102]


def latest_spec_of(req, rev):
    return json.loads(user_text(req).split(f"LATEST SPEC (revision {rev}, as JSON):\n", 1)[1].split("\n", 1)[0])


def test_failure_notice_uses_the_error_text():
    body = nodes()["Post failure notice"]["parameters"]["jsonBody"]
    assert "'**AI step failed:** ' + $json.error" in body
    assert "after 2 attempts" not in body
