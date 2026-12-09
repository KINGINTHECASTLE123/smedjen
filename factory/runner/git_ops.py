"""Git work clone for the agent: prepare branch issue-N, detect new commits, push.

The work clone lives at WORK_DIR, separate from Jacob's dev checkout. Its `origin`
remote holds the plain repository URL. For a GitHub https URL the token is put
into the URL of the one fetch or push command that needs it, never written to git
config and never shown in an error message (GitError redacts it).

With the sandbox (sandbox.py) this clone is the runner's *trusted* clone: it is never
mounted into a container. The agent gets a fresh copy per job (make_workspace), and its
commits come back as a git bundle, which is plain data (import_bundle). So no git config
or hook written by the agent ever runs on the Mac, and every push happens here. Every
git command runs with hooks and fsmonitor off, and push checks the remote first.

Tests use a local bare repository as origin, so no test touches GitHub.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote

GIT_TIMEOUT_S = 300
FETCH_REFSPEC = "+refs/heads/*:refs/remotes/origin/*"
MAX_MESSAGE = 200
# Hooks and fsmonitor can run programs; the runner's git never uses them.
SAFE_CONFIG = ("-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false")
GITHUB_URL_RE = re.compile(r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?(\.git)?$")


class GitError(Exception):
    """A git command failed. The message is short and never contains the token."""


def branch_name(issue: int) -> str:
    return f"issue-{issue}"


def redact(text: str, token: str | None) -> str:
    if not token:
        return text
    for secret in {token, quote(token, safe="")}:
        text = text.replace(secret, "***")
    return text


def check_repo_url(url: str) -> None:
    """Only a GitHub https repository URL, or a local path (tests), may be pushed to."""
    if GITHUB_URL_RE.match(url) or (os.path.isabs(url) and "://" not in url):
        return
    raise GitError(f"refusing to push to unexpected remote {url!r}")


def auth_url(url: str, token: str | None) -> str:
    """https://github.com/... -> https://x-access-token:TOKEN@github.com/...; other URLs unchanged."""
    if token and url.startswith("https://") and "@" not in url.split("/", 3)[2]:
        return f"https://x-access-token:{quote(token, safe='')}@{url[len('https://'):]}"
    return url


class GitOps:
    def __init__(self, work_dir: Path, repo_url: str, token: str | None = None):
        self.work_dir = Path(work_dir).expanduser()
        self.repo_url = repo_url
        self.token = token or None

    # -- helpers --------------------------------------------------------------

    def _git(self, *args: str, cwd: Path | None = None) -> str:
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
        try:
            proc = subprocess.run(
                ["git", *SAFE_CONFIG, *args],
                cwd=cwd or self.work_dir,
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=GIT_TIMEOUT_S,
            )
        except subprocess.TimeoutExpired:
            raise GitError(f"git {args[0]} timed out") from None
        except OSError as exc:
            raise GitError(redact(str(exc), self.token)) from None
        if proc.returncode != 0:
            raise GitError(self._short_message(args[0], proc.stderr or proc.stdout))
        return proc.stdout.strip()

    def _short_message(self, command: str, output: str) -> str:
        lines = [ln.strip() for ln in redact(output, self.token).splitlines() if ln.strip()]
        # Prefer git's own "fatal:"/"error:" line; fall back to the last line.
        line = next((ln for ln in lines if ln.startswith(("fatal:", "error:"))), lines[-1] if lines else "")
        message = f"{command}: {line}" if line else f"{command} failed"
        return message[:MAX_MESSAGE]

    def _remote_url(self) -> str:
        return auth_url(self.repo_url, self.token)

    def _has_ref(self, ref: str) -> bool:
        try:
            self._git("rev-parse", "--verify", "--quiet", ref)
            return True
        except GitError:
            return False

    # -- public API -----------------------------------------------------------

    def ensure_clone(self) -> None:
        """Create the work clone at WORK_DIR if it does not exist yet (init + plain origin).

        Refuses a non-empty folder without .git: prepare() runs `checkout --force` and
        `clean -fdx`, which would delete untracked files there (for example WORK_DIR=~).
        """
        if (self.work_dir / ".git").exists():
            return
        if self.work_dir.exists() and any(self.work_dir.iterdir()):
            raise GitError(f"WORK_DIR {self.work_dir} is not empty and not a git clone; refusing to use it")
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self._git("init", "--quiet")
        self._git("remote", "add", "origin", self.repo_url)

    def prepare(self, issue: int) -> Path:
        """Fetch origin, check out issue-N (from origin/issue-N or origin/main), empty .factory/.

        An existing origin/issue-N gets origin/main merged in, so the agent starts from
        fresh main. A conflict aborts the merge and raises GitError naming the files.
        """
        self.ensure_clone()
        branch = branch_name(issue)
        self._git("fetch", "--prune", "--quiet", self._remote_url(), FETCH_REFSPEC)
        existing = self._has_ref(f"refs/remotes/origin/{branch}")
        base = f"origin/{branch}" if existing else "origin/main"
        self._git("checkout", "--quiet", "--force", "-B", branch, base)
        if existing:
            self._merge_main()
        self._git("clean", "-fdx", "--quiet")  # leftovers from an earlier run
        factory = self.work_dir / ".factory"
        shutil.rmtree(factory, ignore_errors=True)
        factory.mkdir()
        return self.work_dir

    def _merge_main(self) -> None:
        """Merge origin/main into the checked-out branch; on conflict abort and raise GitError."""
        try:
            self._git("merge", "--quiet", "--no-edit", "origin/main")
        except GitError as exc:
            conflicted = self._git("diff", "--name-only", "--diff-filter=U").splitlines()
            if self._has_ref("MERGE_HEAD"):
                self._git("merge", "--abort")
            if not conflicted:
                raise
            message = f"merge with origin/main has conflicts in {', '.join(conflicted)}"
            raise GitError(redact(message, self.token)[:MAX_MESSAGE]) from exc

    def new_commits(self) -> int:
        """Number of non-merge commits on HEAD that are not on origin/main."""
        return int(self._git("rev-list", "--count", "--no-merges", "origin/main..HEAD"))

    def changed_files(self, *paths: str, diff_filter: str | None = None) -> list[str]:
        """Files under paths changed in origin/main...HEAD (since the merge base).

        --no-renames: a renamed file shows as its deleted old path (which exists on
        origin/main) plus its added new path, so diff_filter="MDR" catches the old one.
        """
        args = ["diff", "--name-only", "--no-renames"]
        if diff_filter:
            args.append(f"--diff-filter={diff_filter}")
        out = self._git(*args, "origin/main...HEAD", "--", *paths)
        return [line for line in out.splitlines() if line]

    def push(self, issue: int) -> None:
        """Push issue-N from this clone. The URL is the configured one, checked, never origin's config."""
        check_repo_url(self.repo_url)
        branch = branch_name(issue)
        self._git("push", "--quiet", self._remote_url(), f"{branch}:refs/heads/{branch}")

    # -- sandbox: a fresh copy for the agent, its commits back as a bundle ------

    def head(self) -> str:
        return self._git("rev-parse", "HEAD")

    def make_workspace(self, dest: Path) -> str:
        """Fresh copy of the checked-out branch at dest for the agent; returns its base commit.

        The runner never runs git in dest after this: the agent owns it from here on.
        """
        dest = Path(dest)
        shutil.rmtree(dest, ignore_errors=True)
        dest.parent.mkdir(parents=True, exist_ok=True)
        branch = self._git("rev-parse", "--abbrev-ref", "HEAD")
        self._git("clone", "--quiet", "--no-hardlinks", "--branch", branch, str(self.work_dir), str(dest), cwd=dest.parent)
        self._git("remote", "remove", "origin", cwd=dest)
        for key in ("user.name", "user.email"):
            value = self._config(key) or ("Smedjen agent" if key == "user.name" else "agent@smedjen.invalid")
            self._git("config", key, value, cwd=dest)
        (dest / ".factory").mkdir(exist_ok=True)
        return self.head()

    def _config(self, key: str) -> str:
        try:
            return self._git("config", "--get", key)
        except GitError:
            return ""

    def import_bundle(self, bundle: Path, base: str) -> int:
        """Fast-forward the checked-out branch to the bundle's HEAD; returns the number of new commits.

        The bundle is a file the runner copied out of the agent's folder. The agent's
        commits must build on base: rewritten history is refused.
        """
        self._git("fetch", "--quiet", str(bundle), "HEAD")
        tip = self._git("rev-parse", "FETCH_HEAD")
        try:
            self._git("merge-base", "--is-ancestor", base, tip)
        except GitError:
            raise GitError("the agent's commits do not build on the branch it was given") from None
        count = int(self._git("rev-list", "--count", f"{base}..{tip}"))
        if count:
            self._git("merge", "--quiet", "--ff-only", tip)
        return count

    def finish(self, issue: int, fields: dict) -> dict:
        """After the agent: push on done/question if there are new commits.

        done without new commits -> stuck, "done without changes". Returns the job fields.
        """
        status = fields.get("status")
        if status not in ("done", "question"):
            return fields
        if self.new_commits() == 0:
            if status == "done":
                return {**fields, "status": "stuck", "stuck_reason": "done without changes"}
            return fields
        self.push(issue)
        return fields
