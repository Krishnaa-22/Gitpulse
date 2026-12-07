from __future__ import annotations

import base64
import re
from typing import Any
import requests
from app.core.config import get_settings

GITHUB_API_BASE = "https://api.github.com"
REPO_RE = re.compile(r"^(?:https?://github\.com/)?([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")
PR_RE = re.compile(r"^(?:https?://github\.com/)?([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/pull/(\d+)/?$")

class GitHubError(RuntimeError):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message); self.status_code = status_code

class GitHubClient:
    def __init__(self):
        self.settings = get_settings()
        self.session = requests.Session()
        self.session.headers.update({"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"GitPulse/1.0"})
        if self.settings.github_token:
            self.session.headers["Authorization"] = f"Bearer {self.settings.github_token}"

    def _get(self, path: str, params: dict[str, Any] | None = None):
        r = self.session.get(f"{GITHUB_API_BASE}{path}", params=params, timeout=30)
        if r.status_code == 404: raise GitHubError("GitHub resource not found or private.", 404)
        if r.status_code == 401: raise GitHubError("GitHub token is invalid.", 401)
        if r.status_code == 403:
            remain = r.headers.get("X-RateLimit-Remaining")
            msg = "GitHub API rate limit reached." if remain == "0" else "GitHub API request was forbidden."
            raise GitHubError(msg, 429 if remain == "0" else 403)
        try: r.raise_for_status()
        except requests.RequestException as e: raise GitHubError(f"GitHub API error: {e}") from e
        return r.json()

    def repo(self, owner, repo): return self._get(f"/repos/{owner}/{repo}")
    def languages(self, owner, repo): return self._get(f"/repos/{owner}/{repo}/languages")
    def contributors(self, owner, repo, limit=20): return self._get(f"/repos/{owner}/{repo}/contributors", {"per_page": limit})
    def commits(self, owner, repo, branch=None, limit=30):
        p={"per_page":min(limit,100)}
        if branch: p["sha"]=branch
        return self._get(f"/repos/{owner}/{repo}/commits", p)
    def branches(self, owner, repo, limit=20): return self._get(f"/repos/{owner}/{repo}/branches", {"per_page":min(limit,100)})
    def pulls(self, owner, repo, state="all", limit=30): return self._get(f"/repos/{owner}/{repo}/pulls", {"state":state,"per_page":min(limit,100),"sort":"updated","direction":"desc"})
    def pull(self, owner, repo, number): return self._get(f"/repos/{owner}/{repo}/pulls/{number}")
    def pull_files(self, owner, repo, number): return self._get(f"/repos/{owner}/{repo}/pulls/{number}/files", {"per_page":100})
    def pull_commits(self, owner, repo, number): return self._get(f"/repos/{owner}/{repo}/pulls/{number}/commits", {"per_page":100})
    def issues(self, owner, repo, limit=30): return self._get(f"/repos/{owner}/{repo}/issues", {"state":"all","per_page":min(limit,100)})
    def tree(self, owner, repo, sha): return self._get(f"/repos/{owner}/{repo}/git/trees/{sha}", {"recursive":"1"})
    def user(self, username): return self._get(f"/users/{username}")
    def user_repos(self, username, limit=100): return self._get(f"/users/{username}/repos", {"per_page":min(limit,100),"sort":"updated"})
    def user_events(self, username, limit=100): return self._get(f"/users/{username}/events/public", {"per_page":min(limit,100)})

    def raw_content(self, owner, repo, path, ref):
        from urllib.parse import quote
        url = f"https://raw.githubusercontent.com/{quote(owner)}/{quote(repo)}/{quote(ref, safe='')}/{quote(path, safe='/')}"
        r = requests.get(url, headers={"User-Agent":"GitPulse/1.0"}, timeout=30)
        if r.status_code == 200:
            return r.text
        # Private repos and some unusual refs may require the API content endpoint.
        return self.content(owner, repo, path, ref)

    def content(self, owner, repo, path, ref):
        data=self._get(f"/repos/{owner}/{repo}/contents/{path}", {"ref":ref})
        if data.get("encoding")!="base64": raise GitHubError(f"Unsupported encoding for {path}")
        raw=base64.b64decode(data.get("content", ""))
        return raw.decode("utf-8", errors="replace")

def parse_repo(value: str) -> tuple[str,str]:
    m=REPO_RE.match(value.strip())
    if not m: raise ValueError("Enter a GitHub repository URL or owner/repository.")
    return m.group(1),m.group(2)

def parse_pr(value: str) -> tuple[str,str,int]:
    m=PR_RE.match(value.strip())
    if not m: raise ValueError("Enter a GitHub pull-request URL such as https://github.com/owner/repo/pull/123")
    return m.group(1),m.group(2),int(m.group(3))

# Legacy helpers retained for compatibility
def get_file_content(owner: str, repo: str, file_path: str, ref: str) -> str:
    return GitHubClient().content(owner, repo, file_path, ref)

def get_latest_two_commits(owner: str, repo: str, file_path: str, branch: str = "main") -> tuple[str,str]:
    data=GitHubClient()._get(f"/repos/{owner}/{repo}/commits", {"sha":branch,"path":file_path,"per_page":2})
    if len(data)<2: raise ValueError(f"Not enough commit history for '{file_path}' to compare (found {len(data)}).")
    return data[1]["sha"],data[0]["sha"]
