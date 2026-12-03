#!/usr/bin/env bash
# Create or update Smedjen's labels (10 labels) with colours.
# Usage: factory/scripts/setup_labels.sh [owner/repo]
# Defaults to the repo of the current directory. Requires an authenticated `gh`.
# Safe to re-run: existing labels are updated with --force.
set -euo pipefail

REPO="${1:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}"

ORANGE="F97316"   # human states
PURPLE="8B5CF6"   # AI states
RED="DC2626"      # waiting on you
GREY="9CA3AF"     # done
BLACK="000000"    # flag

label() {
  gh label create "$1" --repo "$REPO" --color "$2" --description "$3" --force
}

label "Ideas"              "$ORANGE" "State: rough task written by Jacob"
label "Refining"           "$PURPLE" "State: AI step is writing the spec"
label "Ready for approval" "$RED"    "State: spec posted, waiting for Jacob"
label "Approved"           "$ORANGE" "State: approved by Jacob, ready to build"
label "Building"           "$PURPLE" "State: coding agent is working"
label "Waiting for you"    "$RED"    "State: agent asked a question"
label "Your QA"            "$RED"    "State: PR open, waiting for Jacob's review"
label "Stuck"              "$RED"    "State: agent failed, gave no status, or timed out"
label "Done"               "$GREY"   "State: PR merged or issue closed"
label "Flagged"            "$BLACK"  "Runner verification found a problem"

echo "Labels set up on $REPO."
