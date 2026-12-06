#!/usr/bin/env bash
# Basic A: start the coding agent by hand on an issue that workflow 02 moved to Building.
#
# Usage: factory/scripts/manual_start.sh <issue-number> [--dry-run]
#   --dry-run  only render .factory/prompt.md (no label check, no branch switch, no agent)
#
# Steps: check the issue (author, open, label Building) -> render the agent prompt from
# factory/prompts/agent-task.md with the newest spec and ALL of Jacob's comments ->
# switch to branch issue-N -> interactive Claude Code session (your normal permission mode; you watch) ->
# show .factory/result.json and the new commits -> on "y": push issue-N and open the PR.
# Workflow 04 then moves the issue to "Your QA" when it sees the PR.
set -euo pipefail

N="${1:?usage: factory/scripts/manual_start.sh <issue-number> [--dry-run]}"
DRY="${2:-}"
REPO="${SMEDJEN_REPO:-KINGINTHECASTLE123/smedjen}"
HUMAN="${SMEDJEN_HUMAN:-KINGINTHECASTLE123}"
MODEL="${SMEDJEN_MODEL:-claude-opus-5-5}"
BRANCH="issue-$N"

die() { echo "manual_start: $*" >&2; exit 1; }
[[ "$N" =~ ^[0-9]+$ ]] || die "issue number must be a number, got '$N'"
cd "$(git rev-parse --show-toplevel)"
mkdir -p .factory

# 1. Fetch the issue and its comments (only Jacob's text reaches the prompt)
gh api "repos/$REPO/issues/$N" > .factory/issue.json
gh api --paginate "repos/$REPO/issues/$N/comments?per_page=100" | python3 -c '
import json, sys
text = sys.stdin.read()
dec, i, out = json.JSONDecoder(), 0, []
while i < len(text):
    if text[i].isspace(): i += 1; continue
    page, i = dec.raw_decode(text, i); out += page
json.dump(out, sys.stdout)' > .factory/comments.json

# 2. Check the issue and render the prompt
TITLE="$(python3 - "$N" "$HUMAN" "$DRY" <<'PY'
import json, sys
n, human, dry = sys.argv[1], sys.argv[2], sys.argv[3] == "--dry-run"
issue = json.load(open(".factory/issue.json"))
comments = json.load(open(".factory/comments.json"))
def fail(msg): sys.exit(f"manual_start: {msg}")
if "pull_request" in issue: fail(f"#{n} is a pull request")
if issue["user"]["login"] != human: fail(f"#{n} was not opened by {human}")
if issue["state"] != "open": fail(f"#{n} is closed")
labels = [l["name"] for l in issue["labels"]]
if "Building" not in labels:
    if not dry: fail(f"#{n} is not in Building (labels: {labels}); run workflow 02 first")
    print(f"warning: #{n} is not in Building (dry run continues)", file=sys.stderr)
mine = [c for c in comments if c["user"]["login"] == human]
marked = lambda c: c["body"].lstrip().startswith("<!-- smedjen:")
specs = [c for c in mine if c["body"].lstrip().startswith("<!-- smedjen:spec")]
if not specs: fail(f"#{n} has no spec comment")
spec = specs[-1]["body"].lstrip().split("\n", 1)[1].strip()
human_comments = [c for c in mine if not marked(c)]
body = (issue.get("body") or "").strip()
parts = []
if body: parts.append(f"### Issue text\n\n{body}")
parts += [f"### Comment {c['created_at'][:16].replace('T', ' ')} UTC\n\n{c['body'].strip()}" for c in human_comments]
tmpl = open("factory/prompts/agent-task.md").read()
prompt = (tmpl.replace("{{number}}", n).replace("{{title}}", issue["title"])
          .replace("{{spec}}", spec).replace("{{comments}}", "\n\n".join(parts) or "_None._"))
open(".factory/prompt.md", "w").write(prompt)
print(issue["title"])
PY
)"
echo "Rendered .factory/prompt.md for #$N: $TITLE"
if [[ "$DRY" == "--dry-run" ]]; then exit 0; fi

# 3. Branch issue-N from the newest main (or continue an existing one)
[[ -z "$(git status --porcelain)" ]] || die "working tree is not clean; commit or stash first"
git fetch -q origin
if git show-ref -q --verify "refs/heads/$BRANCH"; then
  git switch -q "$BRANCH"
elif git show-ref -q --verify "refs/remotes/origin/$BRANCH"; then
  git switch -q -c "$BRANCH" --track "origin/$BRANCH"
else
  git switch -q -c "$BRANCH" origin/main
fi
rm -f .factory/result.json
echo "On branch $BRANCH. Starting Claude Code ($MODEL). Exit the session (/exit) when the agent is done; this script then asks whether to push and open the PR."

# 4. Interactive agent session: no MCP servers from your config; tool approvals follow your normal permission mode
claude --model "$MODEL" --strict-mcp-config "$(cat .factory/prompt.md)" || true

# 5. Result and commits
echo
echo "=== .factory/result.json"
if [[ -f .factory/result.json ]]; then cat .factory/result.json; echo; else echo "(missing: the agent did not write it)"; fi
echo "=== commits on $BRANCH not on main"
COMMITS="$(git log --oneline origin/main..HEAD)"
if [[ -z "$COMMITS" ]]; then echo "(none)"; echo "Nothing to push. Fix by hand or rerun."; exit 0; fi
echo "$COMMITS"
[[ -z "$(git status --porcelain)" ]] || echo "warning: uncommitted changes are left in the working tree (not pushed)"

# 6. Push and open the PR only when you say yes
echo
echo "=================================================================="
read -r -p ">>> Push $BRANCH and open a PR? [y/N] " ANSWER
[[ "$ANSWER" == "y" || "$ANSWER" == "Y" ]] || { echo "Not pushed. Rerun this script or push by hand."; exit 0; }
python3 - "$N" <<'PY' > .factory/pr.md
import json, os, sys
n = sys.argv[1]
r = {}
if os.path.exists(".factory/result.json"):
    try: r = json.load(open(".factory/result.json"))
    except ValueError: r = {}
tests = {True: "passed", False: "failed"}.get(r.get("tests_passed"), "unknown")
print(f"<!-- smedjen:pr issue={n} mode=manual -->")
print(r.get("summary") or "_No summary from the agent._")
print()
print(f"Agent status: {r.get('status', 'unknown')} · tests (agent): {tests} · Basic A (started by hand)")
print()
print(f"Closes #{n}")
PY
git push -q -u origin "$BRANCH"
if gh pr view "$BRANCH" --repo "$REPO" >/dev/null 2>&1; then
  echo "A PR for $BRANCH already exists; the new commits are pushed to it."
else
  gh pr create --repo "$REPO" --base main --head "$BRANCH" --title "#$N: $TITLE" --body-file .factory/pr.md
fi
echo "Done. Workflow 04 moves #$N to Your QA when it sees the PR. Back to main: git switch main"
