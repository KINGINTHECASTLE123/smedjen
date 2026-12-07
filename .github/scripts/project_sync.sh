#!/usr/bin/env bash
# Copy an issue's state label to the Status field of the GitHub project board.
#
# Usage: project_sync.sh ISSUE_NUMBER [ISSUE_NUMBER ...]
# Env:   GH_TOKEN (needs the `project` scope), REPO (owner/name),
#        PROJECT_OWNER (user login), PROJECT_NUMBER.
#
# Reads the issue's current labels (not the event payload, so quick label changes
# cannot race), adds the issue to the project if missing, and sets Status to the
# first state label found. Issues without a state label and pull requests are skipped.
set -euo pipefail

STATES=("Ideas" "Refining" "Ready for approval" "Approved" "Building" "Waiting for you" "Stuck" "Your QA" "Done")

: "${REPO:?}" "${PROJECT_OWNER:?}" "${PROJECT_NUMBER:?}"

project_json=$(gh api graphql -f owner="$PROJECT_OWNER" -F number="$PROJECT_NUMBER" -f query='
query($owner: String!, $number: Int!) {
  user(login: $owner) {
    projectV2(number: $number) {
      id
      field(name: "Status") { ... on ProjectV2SingleSelectField { id options { id name } } }
    }
  }
}')
project_id=$(jq -r '.data.user.projectV2.id' <<<"$project_json")
field_id=$(jq -r '.data.user.projectV2.field.id' <<<"$project_json")

for issue in "$@"; do
  issue_json=$(gh api "repos/$REPO/issues/$issue")
  if jq -e '.pull_request' <<<"$issue_json" >/dev/null; then
    echo "#$issue: pull request, skipped"
    continue
  fi
  labels=$(jq -r '.labels[].name' <<<"$issue_json")
  state=""
  for s in "${STATES[@]}"; do
    if grep -qxF "$s" <<<"$labels"; then state="$s"; break; fi
  done
  if [[ -z "$state" ]]; then
    echo "#$issue: no state label, skipped"
    continue
  fi
  option_id=$(jq -r --arg s "$state" '.data.user.projectV2.field.options[] | select(.name == $s) | .id' <<<"$project_json")
  if [[ -z "$option_id" ]]; then
    echo "#$issue: no Status option named '$state'" >&2
    exit 1
  fi
  content_id=$(jq -r '.node_id' <<<"$issue_json")
  item_id=$(gh api graphql -f project="$project_id" -f content="$content_id" -f query='
mutation($project: ID!, $content: ID!) {
  addProjectV2ItemById(input: {projectId: $project, contentId: $content}) { item { id } }
}' --jq '.data.addProjectV2ItemById.item.id')
  gh api graphql -f project="$project_id" -f item="$item_id" -f field="$field_id" -f option="$option_id" -f query='
mutation($project: ID!, $item: ID!, $field: ID!, $option: String!) {
  updateProjectV2ItemFieldValue(input: {
    projectId: $project, itemId: $item, fieldId: $field,
    value: {singleSelectOptionId: $option}
  }) { projectV2Item { id } }
}' >/dev/null
  echo "#$issue: $state"
done
