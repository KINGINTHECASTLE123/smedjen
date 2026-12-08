"""metrics.py builds the evaluation table; JobStore.finish keeps a run log (#70)."""

import json
from pathlib import Path

import metrics
from jobs import JobStore

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "metrics"
ISSUES = FIXTURES / "issues.json"
JOBS = FIXTURES / "jobs.json"
RUNS = FIXTURES / "runs.jsonl"

HEADER = (
    "| Issue | Title | Spec revisions | Questions (refinement) | Questions (build) | Attempts | Stuck "
    "| Result | Agent minutes | Turns | Cost (USD) |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|\n"
)
ROW_25 = "| #25 | P5 Fixed costs | 1 | 0 | 1 | 1 | 0 | Waiting for you | 0.5 | 6 | 0.33 |\n"
EXPECTED = (
    HEADER
    + "| #22 | P2 CLI | 2 | 2 | 0 | 1 | 0 | done | 0.9 | 8 | 0.45 |\n"
    + "| #24 | P4 Fuel | 2 | 0 | 0 | 3 | 1 | done | 4.4 | 21 | 0.95 |\n"
    + ROW_25
    + "| **Total** | 3 issues | 5 | 2 | 1 | 5 | 1 | 2 done | 5.8 | 35 | 1.73 |\n"
)


def _run(capsys, *argv):
    code = metrics.main([str(a) for a in argv])
    out, err = capsys.readouterr()
    return code, out, err


def test_finish_appends_to_run_log(tmp_path):
    store = JobStore(tmp_path)
    runs = tmp_path / "runs.jsonl"
    store.start({"issue": 7, "title": "T", "attempt": 1})
    first = store.finish(7, status="stuck", agent_turns=3)
    lines = runs.read_text(encoding="utf-8").splitlines()
    assert [json.loads(l) for l in lines] == [first]
    assert json.loads(lines[0]) == json.loads((tmp_path / "jobs.json").read_text())["7"]

    store.ack(7)
    store.start({"issue": 7, "title": "T", "attempt": 2})
    second = store.finish(7, status="done", agent_turns=5)
    lines = runs.read_text(encoding="utf-8").splitlines()
    assert [json.loads(l) for l in lines] == [first, second]


def test_metrics_table_from_fixtures(capsys):
    code, out, err = _run(capsys, "--issues", ISSUES, "--jobs", JOBS, "--runs", RUNS)
    assert (code, out, err) == (0, EXPECTED, "")


def test_metrics_only(capsys):
    code, out, _ = _run(capsys, "--issues", ISSUES, "--jobs", JOBS, "--runs", RUNS, "--only", "25")
    assert code == 0
    assert out == (
        HEADER + ROW_25
        + "| **Total** | 1 issue | 1 | 0 | 1 | 1 | 0 | 0 done | 0.5 | 6 | 0.33 |\n"
    )


def test_metrics_without_runner_data(capsys, tmp_path):
    code, out, _ = _run(
        capsys, "--issues", ISSUES, "--jobs", tmp_path / "jobs.json", "--runs", tmp_path / "runs.jsonl"
    )
    assert code == 0
    lines = out.splitlines()
    assert lines[2] == "| #22 | P2 CLI | 2 | 2 | 0 | 1 | 0 | done | – | – | – |"
    assert all(line.endswith("| – | – | – |") for line in lines[2:5])
    assert lines[5] == "| **Total** | 3 issues | 5 | 2 | 1 | 5 | 1 | 2 done | 0.0 | 0 | 0.00 |"


def test_metrics_bad_issues_file(capsys, tmp_path):
    missing = tmp_path / "missing.json"
    code, out, err = _run(capsys, "--issues", missing, "--jobs", JOBS, "--runs", RUNS)
    assert code == 1 and out == ""
    assert err.startswith(f"metrics: cannot read {missing}: ")

    bad = tmp_path / "bad.json"
    bad.write_text("[{not json", encoding="utf-8")
    code, out, err = _run(capsys, "--issues", bad, "--jobs", JOBS, "--runs", RUNS)
    assert code == 1 and out == ""
    assert err.startswith(f"metrics: cannot read {bad}: ")
