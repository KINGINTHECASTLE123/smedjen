"""The agent sandbox (Advanced: a safe agent). See factory/agent/README.md.

AGENT_SANDBOX=container (default): the agent runs in the image smedjen-agent on the
closed network smedjen-agent (only the allow-list proxy reaches the outside), and the
runner's own tests run in the same image with no network. Neither container gets the
Docker socket, the host home, SSH keys or any host file except the job's copy (/work).
The agent container gets exactly two variables from the runner: the proxy address and
CLAUDE_CODE_OAUTH_TOKEN, passed by name only (`-e NAME`), so the value never appears on
a command line or in a log. The test container gets no secret at all.

AGENT_SANDBOX=host: the old way (agent and tests on the Mac). Only when set explicitly;
the runner never falls back to it by itself.
"""

from __future__ import annotations

import os
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path

MODES = ("container", "host")
DEFAULT_MODE = "container"
IMAGE = "smedjen-agent"
NETWORK = "smedjen-agent"
PROXY_URL = "http://proxy:8888"
TOKEN_ENV = "CLAUDE_CODE_OAUTH_TOKEN"
MAX_FILE_BYTES = 50 * 1024 * 1024
DOCKER_TIMEOUT_S = 60

# Shared by the agent and the test container: read-only image, no privileges, limits,
# a throwaway home, and only the job's copy mounted.
HARDENING = [
    "--rm", "--read-only",
    "--tmpfs", "/tmp", "--tmpfs", "/home/node:uid=1000,gid=1000",
    "--user", "1000:1000",
    "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
    "--pids-limit", "256", "--memory", "4g",
]


class SandboxError(Exception):
    """The sandbox cannot be used (Docker, image or network missing). Never a reason to fall back."""


def mode_from_env() -> str:
    """AGENT_SANDBOX, default container. An unknown value is an error, never a fallback."""
    value = (os.environ.get("AGENT_SANDBOX") or DEFAULT_MODE).strip().lower()
    if value not in MODES:
        raise SandboxError(f"AGENT_SANDBOX={value!r} is not one of {', '.join(MODES)}")
    return value


@dataclass(frozen=True)
class Sandbox:
    image: str = IMAGE
    network: str = NETWORK
    docker: str = "docker"

    def _mount(self, workdir: Path) -> list[str]:
        return ["-v", f"{Path(workdir).resolve()}:/work", "-w", "/work"]

    def agent_args(self, workdir: Path, name: str, command: list[str]) -> list[str]:
        """docker run for the agent: closed network via the proxy, the Claude token by name only."""
        return [
            self.docker, "run", "--name", name, *HARDENING,
            "--network", self.network,
            "-e", f"HTTPS_PROXY={PROXY_URL}", "-e", f"HTTP_PROXY={PROXY_URL}",
            "-e", TOKEN_ENV,
            *self._mount(workdir), self.image, *command,
        ]

    def tool_args(self, workdir: Path, command: list[str], name: str) -> list[str]:
        """docker run with no network and no secrets: the runner's tests and git bundle."""
        return [self.docker, "run", "--name", name, *HARDENING, "--network", "none",
                *self._mount(workdir), self.image, *command]

    def kill(self, name: str) -> None:
        subprocess.run([self.docker, "rm", "-f", name], capture_output=True, timeout=DOCKER_TIMEOUT_S, check=False)

    def check_ready(self) -> None:
        """Image and network must exist (the proxy itself is checked by check_sandbox.sh)."""
        for what, args in (("image", ["image", "inspect", self.image]), ("network", ["network", "inspect", self.network])):
            try:
                proc = subprocess.run([self.docker, *args], capture_output=True, timeout=DOCKER_TIMEOUT_S, check=False)
            except (OSError, subprocess.TimeoutExpired) as exc:
                raise SandboxError(f"docker not available: {exc}") from None
            if proc.returncode != 0:
                raise SandboxError(f"{what} {args[-1]} missing (docker compose -f factory/agent/compose.yml ...)")


def read_untrusted(root: Path, *parts: str, max_bytes: int = MAX_FILE_BYTES) -> bytes | None:
    """Read root/parts... written by the agent, without following any symlink.

    Every directory and the file itself are opened with O_NOFOLLOW relative to the
    previous one, so a symlink planted by the agent (for example .factory -> ~/.ssh)
    is refused instead of read. Only a regular file up to max_bytes is returned.
    """
    fds: list[int] = []
    try:
        fds.append(os.open(root, os.O_RDONLY | os.O_DIRECTORY))
        for part in parts[:-1]:
            fds.append(os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fds[-1]))
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW, dir_fd=fds[-1])
        fds.append(fd)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > max_bytes:
            return None
        with os.fdopen(os.dup(fd), "rb") as handle:
            return handle.read(max_bytes + 1)[:max_bytes]
    except OSError:
        return None
    finally:
        for fd in reversed(fds):
            os.close(fd)
