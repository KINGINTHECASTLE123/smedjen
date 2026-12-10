"""Tests for the refinement evaluation harness (factory/eval/refine_eval.py), without Ollama."""

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("refine_eval", REPO / "factory" / "eval" / "refine_eval.py")
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)

CASE = {"id": "107-r2", "issue_acs": 5}


def ac(check, when="saveBudget('2026-12', 3000) is called"):
    return {"id": "AC1", "given": "a storage", "when": when, "then": "it returns the budget", "check": check}


def spec_with(acs):
    return {"title": "t", "goal": "g", "acceptance_criteria": acs}


def calls(tin=3000, tout=1500):
    return [{"tokens_in": tin, "tokens_out": tout, "seconds": 60}]


def test_issue_acs_counts_bullets_under_the_heading():
    body = "Formål\nx\n\nAcceptkriterier\n- one\n- two\n  more\n- three\n\nNoter\n- not this"
    assert ev.issue_acs(body) == 3


def test_good_spec_passes():
    s = ev.score({"id": "85-r1", "issue_acs": 3}, spec_with([ac("`a`"), ac("`b`"), ac("Manual: look")]), 8192, calls())
    assert s["passes"] and s["manual_ok"] and s["unique_names"]
    assert s["node_call_share"] == 1.0


def test_manual_not_last_and_duplicate_names_fail():
    s = ev.score({"id": "85-r1", "issue_acs": 3}, spec_with([ac("Manual: look"), ac("`a`"), ac("`A`")]), 8192, calls())
    assert not s["manual_ok"] and not s["unique_names"] and not s["passes"]


def test_too_many_criteria_and_forbidden_words_fail():
    acs = [ac(f"`t{i}`") for i in range(9)] + [ac("`del`", when="deleteBudget() is called")]
    s = ev.score(CASE, spec_with(acs), 8192, calls())
    assert not s["ac_within"] and s["forbidden"] == ["delet"] and not s["passes"]


def test_over_num_ctx_fails_and_is_reported():
    s = ev.score({"id": "85-r1", "issue_acs": 3}, spec_with([ac("`a`")]), 8192, calls(7000, 1500))
    assert s["over_ctx"] and s["max_ctx_used"] == 8500 and not s["passes"]


def test_v3_criteria_are_scored_by_their_check_value():
    acs = [ac("test"), ac("test"), ac("manual")]
    s = ev.score({"id": "85-r1", "issue_acs": 3}, spec_with(acs), 8192, calls())
    assert s["manual_count"] == 1 and s["manual_ok"] and s["unique_names"] and s["passes"]


def test_no_spec_scores_as_failed():
    assert ev.score(CASE, None, 8192, calls())["passes"] is False


def test_feedback_points_for_107_r2():
    acs = [ac("`saves a budget` in budget.js", when="saveBudget() then loadBudget() and monthSummary()"),
           ac("`rejects empty, zero and negative`"),
           {**ac("`equal is within`"), "then": "spending equal to the budget shows Inden for budget"}]
    s = ev.score(CASE, spec_with(acs), 8192, calls())
    assert all(s["feedback"].values()), s["feedback"]


def has_ref(ref):
    return subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", f"{ref}^{{commit}}"], capture_output=True).returncode == 0


# HEAD always exists; the old variant refs only in a full clone (CI checks out one commit)
@pytest.mark.parametrize("ref", ["HEAD", "6dd918d", "5d5b18e", "refine-schema-v2"])
def test_replay_with_a_fake_model_runs_the_workflow_code(monkeypatch, ref):
    """A first answer with an empty field is retried; the second answer is rendered as a spec."""
    if not has_ref(ref):
        pytest.skip(f"{ref} is not in this clone")
    v = ev.load_variant(ref)
    case = next(c for c in json.loads(ev.CASES_FILE.read_text()) if c["id"] == "85-r1")
    good = {"title": "Add expenses", "goal": "Record expenses.", "why": "Jacob wants to track spending.",
            "context": "MyBudget", "requirements": ["Store expenses"], "constraints": [],
            "acceptance_criteria": [{**ac("`adds an expense`", when="addExpense(storage, e) is called"), "id": "AC1"},
                                    {**ac("Manual: open index.html and add one"), "id": "AC2"}],
            "test_plan": "Node tests in mybudget/tests/expenses.test.js.", "depends_on": [], "out_of_scope": [],
            "questions": [], "size": "S", "advice": "Approve."}
    if "acceptance_criteria" in v["schema"] and '"test", "manual"' in v["schema"]:  # schema v3
        good = good | {"applied_feedback": [], "acceptance_criteria": [
            {"given": "no expenses", "when": "Jacob adds 50 kr", "then": "one expense of 50 kr", "check": "test"},
            {"given": "MyBudget is open", "when": "Jacob adds one", "then": "it is listed", "check": "manual"}]}
    elif "unit_checks" in v["schema"]:  # schema v2 (variant C)
        good = {k: x for k, x in good.items() if k != "acceptance_criteria"} | {"applied_feedback": [],
                "unit_checks": [{"test_file": "mybudget/tests/expenses.test.js", "test_name": "adds an expense",
                                 "given": "an empty storage", "call": "addExpense(storage, e)", "expect": "one expense"}],
                "manual_check": [{"action": "open index.html and add one", "expect": "it is listed"}]}
    answers = [{"message": {"content": json.dumps({**good, "title": ""})}, "prompt_eval_count": 1700, "eval_count": 400},
               {"message": {"content": json.dumps(good)}, "prompt_eval_count": 1800, "eval_count": 420}]
    seen = []

    def fake_call(url, body):
        seen.append(body)
        r = answers[len(seen) - 1]
        return r, {"seconds": 1.0, "tokens_in": r["prompt_eval_count"], "tokens_out": r["eval_count"],
                   "ollama_peak_mb": 0, "free_low_pct": 80, "ollama_ps_size": None}

    monkeypatch.setattr(ev, "call", fake_call)
    row = ev.replay(v, case, "http://x", 8192)
    assert len(seen) == 2 and all(b["options"]["num_ctx"] == 8192 for b in seen)
    assert row["valid_first"] is False and row["ok"] is True
    assert "Add expenses" in row["markdown"]
    assert row["score"]["passes"] and row["score"]["manual_count"] == 1


def test_blind_review_hides_everything_that_reveals_the_variant():
    md = "\n".join(["<!-- smedjen:spec rev=2 depends=85 size=M kind=product -->", "## Spec for #107: t", "",
                    "> ⚠️ **n8n check:** 15 acceptance criteria. Check these points before you approve.", "",
                    "### Context", "c", "", "### Changes from your feedback", "- a → b", "",
                    "### Requirements", "1. r", "", "<sub>Revision 2 · qwen3:14b · 133 s · tokens 1 in + 2 out</sub>"])
    out = ev.strip_meta(md)
    assert out == "## Spec for #107: t\n\n### Context\nc\n\n### Requirements\n1. r"
