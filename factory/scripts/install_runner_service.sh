#!/usr/bin/env bash
# Run the runner as a macOS LaunchAgent: started at login, restarted if it stops.
#
# Usage: factory/scripts/install_runner_service.sh            install (or reinstall) and start
#        factory/scripts/install_runner_service.sh --uninstall stop and remove
#
# The plist is generated here, not committed, because it holds machine-specific paths.
# launchd starts programs with a minimal PATH, so the PATH is built from where python3,
# claude, git and node are found now (the runner, the agent and verify.py need all four).
# The runner runs factory/scripts/start_runner.sh, which reads nothing secret itself;
# the runner reads factory/runner/.env. Log: factory/runner/state/runner.log (git-ignored).
set -euo pipefail

LABEL="dk.smedjen.runner"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
LOG="$REPO/factory/runner/state/runner.log"
DOMAIN="gui/$(id -u)"

stop_service() {
  launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
}

if [[ "${1:-}" == "--uninstall" ]]; then
  stop_service
  rm -f "$PLIST"
  echo "install_runner_service: stopped and removed $LABEL"
  exit 0
fi

dirs=()
for cmd in python3 claude git node; do
  path="$(command -v "$cmd")" || { echo "install_runner_service: $cmd not found on PATH" >&2; exit 1; }
  dirs+=("$(dirname "$path")")
done
RUN_PATH="$(printf '%s\n' "${dirs[@]}" /usr/local/bin /usr/bin /bin /usr/sbin /sbin | awk '!seen[$0]++' | paste -sd: -)"

mkdir -p "$(dirname "$PLIST")" "$(dirname "$LOG")"
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>$REPO/factory/scripts/start_runner.sh</string>
  </array>
  <key>WorkingDirectory</key><string>$REPO</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key><string>$RUN_PATH</string>
    <key>HOME</key><string>$HOME</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>30</integer>
  <key>StandardOutPath</key><string>$LOG</string>
  <key>StandardErrorPath</key><string>$LOG</string>
</dict>
</plist>
EOF
plutil -lint "$PLIST" >/dev/null

stop_service
launchctl bootstrap "$DOMAIN" "$PLIST"
echo "install_runner_service: $LABEL installed and started"
echo "install_runner_service: log $LOG"
echo "install_runner_service: status: launchctl print $DOMAIN/$LABEL | grep state"
