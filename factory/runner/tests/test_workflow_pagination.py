"""Workflows 01, 02 and 04 read every page of issues, not just the first 100.

GitHub's issues endpoint also returns pull requests, at most 100 per page. Without
pagination, an issue created after the first 100 issues and PRs was never seen (#102).
"""

import json
from pathlib import Path

import pytest

WORKFLOWS = Path(__file__).resolve().parents[2] / "n8n" / "workflows"


def get_issues(file):
    wf = json.loads((WORKFLOWS / file).read_text(encoding="utf-8"))
    return next(n for n in wf["nodes"] if n["name"] == "Get issues")


@pytest.mark.parametrize("file", ["01-refine.json", "02-start-task.json", "04-track-prs.json"])
def test_get_issues_follows_every_page(file):
    params = get_issues(file)["parameters"]
    query = {p["name"]: p["value"] for p in params["queryParameters"]["parameters"]}
    assert query["per_page"] == "100"
    assert "page" not in query

    pag = params["options"]["pagination"]["pagination"]
    assert pag["paginationMode"] == "updateAParameterInEachRequest"
    assert pag["parameters"]["parameters"] == [{"type": "qs", "name": "page", "value": "={{ $pageCount + 1 }}"}]
    # Stop at the first page that is not full; the cap keeps a bad response from looping.
    assert pag["paginationCompleteWhen"] == "other"
    assert pag["completeExpression"] == "={{ $response.body.length < 100 }}"
    assert pag["limitPagesFetched"] is True
    assert pag["maxRequests"] == 10
