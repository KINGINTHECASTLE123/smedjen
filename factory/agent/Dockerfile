# Smedjen agent sandbox: Claude Code plus the tools a task needs
# (Node for MyBudget, Python + pytest for the runner's own tests, git to commit).
# Built on the host, where the network is open. It runs on the closed network
# smedjen-agent, where only the proxy can reach the outside (see compose.yml).
FROM node:24-bookworm-slim

ARG CLAUDE_CODE_VERSION=2.1.337

RUN apt-get update \
 && apt-get install -y --no-install-recommends git python3 python3-venv ca-certificates curl \
 && rm -rf /var/lib/apt/lists/*

# The runner's test dependencies, so a factory task can run python -m pytest factory/runner/tests.
COPY runner/requirements.txt /tmp/requirements.txt
RUN python3 -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt \
 && rm /tmp/requirements.txt

RUN npm install -g "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}" && npm cache clean --force

# No telemetry, error reports or self-updates: the model API is the only traffic we allow.
ENV PATH=/opt/venv/bin:$PATH \
    HOME=/home/node \
    CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 \
    DISABLE_AUTOUPDATER=1

# The base image's unprivileged user (uid 1000). Never root.
USER node
WORKDIR /work
