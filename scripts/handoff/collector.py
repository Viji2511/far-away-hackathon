"""
scripts/handoff/collector.py
---------------------------
Modular service for collecting, parsing, and normalizing git and GitHub changes
to prepare a HandoffContext JSON.
"""

import os
import json
import subprocess
import re
import requests
from typing import Dict, Any, List, Optional

class HandoffContextCollector:
    def __init__(
        self,
        event_name: Optional[str] = None,
        event_path: Optional[str] = None,
        github_token: Optional[str] = None,
        max_diff_chars: int = 100000,
        api_url: str = "https://api.github.com"
    ):
        # Read from environment defaults if not provided
        self.event_name = event_name or os.environ.get("GITHUB_EVENT_NAME")
        self.event_path = event_path or os.environ.get("GITHUB_EVENT_PATH")
        self.github_token = github_token or os.environ.get("GITHUB_TOKEN")
        self.max_diff_chars = max_diff_chars
        self.api_url = api_url.rstrip("/")

        self.payload: Dict[str, Any] = {}
        self._load_event_payload()

    def _load_event_payload(self) -> None:
        """Loads the GitHub Actions webhook event payload if the path exists."""
        if self.event_path and os.path.exists(self.event_path):
            try:
                with open(self.event_path, "r", encoding="utf-8") as f:
                    self.payload = json.load(f)
                print(f"Successfully loaded GitHub event payload from: {self.event_path}")
            except Exception as e:
                print(f"Warning: Failed to parse event payload at {self.event_path}: {e}")
        else:
            if self.event_path:
                print(f"Warning: Event payload path {self.event_path} does not exist.")

    def _get_api_headers(self, accept_diff: bool = False) -> Dict[str, str]:
        """Prepares headers for GitHub API requests."""
        headers = {
            "Accept": "application/vnd.github.v3+json" if not accept_diff else "application/vnd.github.diff",
            "User-Agent": "HandoffContextCollector-Agent"
        }
        if self.github_token:
            # Both Token and Bearer headers are accepted by GitHub API
            headers["Authorization"] = f"token {self.github_token}"
        return headers

    def _query_github_api(self, endpoint: str, accept_diff: bool = False) -> Optional[Any]:
        """Queries the GitHub REST API and handles errors gracefully."""
        url = f"{self.api_url}/{endpoint.lstrip('/')}"
        headers = self._get_api_headers(accept_diff=accept_diff)
        
        # Obfuscate token for logging
        logged_headers = headers.copy()
        if "Authorization" in logged_headers:
            logged_headers["Authorization"] = "token [REDACTED]"
            
        print(f"Querying GitHub API: GET {url}")
        
        try:
            response = requests.get(url, headers=headers, timeout=15)
            if response.status_code == 200:
                if accept_diff:
                    return response.text
                return response.json()
            else:
                print(f"Warning: API query failed with status {response.status_code}: {response.text}")
                return None
        except Exception as e:
            print(f"Warning: Failed to query GitHub API endpoint {endpoint}: {e}")
            return None

    def _run_git_command(self, args: List[str]) -> Optional[str]:
        """Helper to run a local git CLI command in the current workspace."""
        try:
            result = subprocess.run(
                ["git"] + args,
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip()
        except Exception as e:
            print(f"Warning: Git command 'git {' '.join(args)}' failed: {e}")
            return None

    def _extract_repo_from_git(self) -> str:
        """Fallback to extract repo owner/name from local git origin URL."""
        remote_url = self._run_git_command(["config", "--get", "remote.origin.url"])
        if remote_url:
            # Matches formats:
            # https://github.com/owner/repo.git or git@github.com:owner/repo.git
            match = re.search(r"github\.com[:/]([^/]+/[^/.]+)(?:\.git)?", remote_url)
            if match:
                return match.group(1)
        return "Unknown/Repository"

    def _get_associated_pr(self, repo: str, commit_sha: str) -> Optional[Dict[str, Any]]:
        """Queries the GitHub API to check if there is an associated PR for a commit."""
        if not self.github_token:
            return None
        endpoint = f"repos/{repo}/commits/{commit_sha}/pulls"
        prs = self._query_github_api(endpoint)
        if prs and isinstance(prs, list) and len(prs) > 0:
            # Return the first matching open or closed PR
            return prs[0]
        return None

    def _truncate_diff(self, diff_text: Optional[str]) -> str:
        """Safely truncates diffs that exceed the configured character limit."""
        if not diff_text:
            return ""
        if len(diff_text) <= self.max_diff_chars:
            return diff_text

        print(f"Safeguard triggered: Truncating diff from {len(diff_text)} to {self.max_diff_chars} characters.")
        truncated = diff_text[:self.max_diff_chars]
        last_newline = truncated.rfind("\n")
        if last_newline != -1:
            truncated = truncated[:last_newline]

        return (
            f"{truncated}\n\n"
            f"[Diff truncated: exceeded maximum limit of {self.max_diff_chars} characters. "
            f"Original size was {len(diff_text)} characters.]"
        )

    def _collect_via_api(
        self, repo: str, base_sha: Optional[str], head_sha: str
    ) -> Dict[str, Any]:
        """Collects changed files, status classifications, and unified diff using GitHub REST API."""
        context = {
            "changed_files": [],
            "additions": [],
            "modifications": [],
            "deletions": [],
            "diff": ""
        }

        # Check if we should use compare API or commit API
        # Compare API works if base_sha exists and is not all zeros
        is_first_commit = not base_sha or base_sha == "0000000000000000000000000000000000000000"
        
        if is_first_commit:
            print("First commit or branch creation. Querying single commit API...")
            json_endpoint = f"repos/{repo}/commits/{head_sha}"
            diff_endpoint = f"repos/{repo}/commits/{head_sha}"
        else:
            print(f"Comparing commit history: {base_sha}...{head_sha}")
            json_endpoint = f"repos/{repo}/compare/{base_sha}...{head_sha}"
            diff_endpoint = f"repos/{repo}/compare/{base_sha}...{head_sha}"

        # 1. Fetch metadata JSON to parse file paths and statuses
        metadata = self._query_github_api(json_endpoint)
        if metadata is None:
            raise RuntimeError(f"Failed to fetch metadata from GitHub API endpoint: {json_endpoint}")

        files_list = metadata.get("files", [])
        for f in files_list:
            filename = f.get("filename")
            status = f.get("status", "modified")
            context["changed_files"].append(filename)
            
            if status == "added":
                context["additions"].append(filename)
            elif status == "removed":
                context["deletions"].append(filename)
            else:
                context["modifications"].append(filename)

        # 2. Fetch the raw unified diff
        diff_text = self._query_github_api(diff_endpoint, accept_diff=True)
        if diff_text is None:
            raise RuntimeError(f"Failed to fetch diff from GitHub API endpoint: {diff_endpoint}")

        context["diff"] = self._truncate_diff(diff_text)

        return context

    def _collect_via_git(self, base_sha: Optional[str], head_sha: str) -> Dict[str, Any]:
        """Collects changed files and diff using local git commands as fallback/offline mode."""
        print("Falling back to local git CLI...")
        context = {
            "changed_files": [],
            "additions": [],
            "modifications": [],
            "deletions": [],
            "diff": ""
        }

        is_first_commit = not base_sha or base_sha == "0000000000000000000000000000000000000000"

        # Define comparison targets for diff
        if is_first_commit:
            # Compare the single head commit
            name_status_cmd = ["show", "--name-status", "--pretty=format:", head_sha]
            diff_cmd = ["show", "--pretty=format:", head_sha]
        else:
            name_status_cmd = ["diff", "--name-status", base_sha, head_sha]
            diff_cmd = ["diff", base_sha, head_sha]

        # 1. Run git diff name-status to class changes
        status_output = self._run_git_command(name_status_cmd)
        if status_output:
            for line in status_output.splitlines():
                line = line.strip()
                if not line:
                    continue
                parts = line.split(None, 1)
                if len(parts) == 2:
                    status_code, file_path = parts
                    # In git, renames are R100 old_file new_file
                    # For simplicity, extract the last path item
                    file_path = file_path.split()[-1]
                    context["changed_files"].append(file_path)

                    if status_code.startswith("A"):
                        context["additions"].append(file_path)
                    elif status_code.startswith("D"):
                        context["deletions"].append(file_path)
                    else:
                        # Modified (M), Renamed (R), Type changed (T), etc.
                        context["modifications"].append(file_path)

        # 2. Run git diff for raw content
        diff_text = self._run_git_command(diff_cmd)
        if diff_text:
            context["diff"] = self._truncate_diff(diff_text)
        else:
            context["diff"] = "Error: Could not retrieve diff via local git command."

        return context

    def collect_context(self) -> Dict[str, Any]:
        """Executes the extraction pipeline and normalizes the payload into a HandoffContext schema."""
        # 1. Base details from payload or environment
        repo = self.payload.get("repository", {}).get("full_name") or self._extract_repo_from_git()
        event_type = self.event_name or ("pull_request" if "pull_request" in self.payload else "push")

        # 2. Event-specific extraction
        commit_sha = ""
        prev_sha = None
        branch_name = ""
        author = ""
        commit_message = ""

        # Pull Request details
        pr_number = None
        pr_title = None
        pr_description = None
        base_branch = None
        head_branch = None

        if event_type == "pull_request":
            pr_data = self.payload.get("pull_request", {})
            pr_number = pr_data.get("number") or self.payload.get("number")
            pr_title = pr_data.get("title")
            pr_description = pr_data.get("body")
            
            commit_sha = pr_data.get("head", {}).get("sha", "")
            prev_sha = pr_data.get("base", {}).get("sha")
            branch_name = pr_data.get("head", {}).get("ref", "")
            
            base_branch = pr_data.get("base", {}).get("ref")
            head_branch = pr_data.get("head", {}).get("ref")
            author = pr_data.get("user", {}).get("login", "")
            
            # For PR, try to query head commit message
            if commit_sha:
                # If we have a local checkout, we can get commit message of head
                local_msg = self._run_git_command(["log", "-1", "--format=%B", commit_sha])
                if local_msg:
                    commit_message = local_msg
                elif self.github_token:
                    # Fetch head commit from API to get commit message
                    commit_data = self._query_github_api(f"repos/{repo}/commits/{commit_sha}")
                    if commit_data:
                        commit_message = commit_data.get("commit", {}).get("message", "")
                
                # Fallback to PR title/description if commit message still not found
                if not commit_message:
                    commit_message = f"PR Update: {pr_title or ''}\n\n{pr_description or ''}".strip()

        else: # Event is push or fallback
            commit_sha = self.payload.get("after") or self._run_git_command(["rev-parse", "HEAD"]) or ""
            prev_sha = self.payload.get("before")
            
            ref = self.payload.get("ref", "")
            if ref:
                branch_name = ref.replace("refs/heads/", "").replace("refs/tags/", "")
            else:
                branch_name = self._run_git_command(["rev-parse", "--abbrev-ref", "HEAD"]) or "unknown"
                
            head_commit = self.payload.get("head_commit", {})
            if head_commit:
                author = head_commit.get("author", {}).get("username") or head_commit.get("author", {}).get("name") or ""
                commit_message = head_commit.get("message", "")
            
            if not author:
                author = self.payload.get("pusher", {}).get("name") or self._run_git_command(["log", "-1", "--format=%an"]) or ""
            if not commit_message:
                commit_message = self._run_git_command(["log", "-1", "--format=%B"]) or ""

            # Standardized Push edge case: query if push is associated with an active PR
            if commit_sha and repo:
                pr = self._get_associated_pr(repo, commit_sha)
                if pr:
                    pr_number = pr.get("number")
                    pr_title = pr.get("title")
                    pr_description = pr.get("body")
                    base_branch = pr.get("base", {}).get("ref")
                    head_branch = pr.get("head", {}).get("ref")

        # 3. Retrieve files list and diff
        change_context = {
            "changed_files": [],
            "additions": [],
            "modifications": [],
            "deletions": [],
            "diff": ""
        }

        # Try API first if we have a token (or if no local git files found/accessible)
        # Note: If GITHUB_TOKEN is available, we strongly prefer API in CI because shallow clone won't have base commits
        api_worked = False
        if self.github_token and repo and commit_sha:
            try:
                change_context = self._collect_via_api(repo, prev_sha, commit_sha)
                api_worked = True
            except Exception as e:
                print(f"Warning: API collection failed: {e}. Trying git fallback...")

        # If API was not used or failed, fall back to local Git command
        if not api_worked and commit_sha:
            try:
                change_context = self._collect_via_git(prev_sha, commit_sha)
            except Exception as e:
                print(f"Error: Git fallback failed: {e}")
                change_context["diff"] = "Error: Could not retrieve diff. API failed and local git failed."

        # 4. Construct final normalized object
        handoff_context = {
            "repository": repo,
            "event_type": event_type,
            "commit": commit_sha,
            "author": author,
            "branch": branch_name,
            "pr_number": pr_number,
            "pr_title": pr_title,
            "pr_description": pr_description,
            "base_branch": base_branch,
            "head_branch": head_branch,
            "changed_files": change_context["changed_files"],
            "additions": change_context["additions"],
            "modifications": change_context["modifications"],
            "deletions": change_context["deletions"],
            "diff": change_context["diff"],
            "commit_message": commit_message
        }

        return handoff_context
