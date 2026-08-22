#!/usr/bin/env python3
"""
notes.py
--------
Developer-facing CLI tool to retrieve the AI Development Handoff corresponding
to the developer's most recent push or pull request, or specific commit/PR,
and download/save it locally to handoffs/ without generating a new LLM response.
"""

import os
import sys
import argparse
import subprocess
import re
import json
import zipfile
import io
import requests
from typing import Dict, Any, List, Optional, Tuple

# Ensure we can import from scripts/
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scripts.handoff.collector import HandoffContextCollector
from scripts.handoff.github_integration import GitHubIntegration

def get_git_metadata() -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
    """
    Detects local Git repository metadata:
    - repository owner/name
    - current branch
    - current user (author)
    - latest local commit SHA
    """
    collector = HandoffContextCollector()
    
    # 1. Detect repository owner/name
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        repo = collector._extract_repo_from_git()
    if repo == "Unknown/Repository":
        repo = None
        
    # 2. Detect branch
    branch = os.environ.get("GITHUB_REF_NAME")
    if not branch:
        branch = collector._run_git_command(["rev-parse", "--abbrev-ref", "HEAD"])
        
    # 3. Detect latest local commit SHA
    commit_sha = collector._run_git_command(["rev-parse", "HEAD"])
    
    # 4. Detect current user (author)
    author = collector._run_git_command(["config", "user.name"])
    if not author:
        author = collector._run_git_command(["log", "-1", "--format=%an"])
        
    return repo, branch, commit_sha, author

def get_github_token() -> str:
    """Retrieves and validates the GITHUB_TOKEN environment variable."""
    integration = GitHubIntegration()
    token = integration.token
    if not token:
        print("Error: GITHUB_TOKEN environment variable is not set.", file=sys.stderr)
        print("Please configure it to access the GitHub API:", file=sys.stderr)
        print("  Windows (PowerShell): $env:GITHUB_TOKEN=\"your_github_token\"", file=sys.stderr)
        print("  Linux/macOS         : export GITHUB_TOKEN=\"your_github_token\"", file=sys.stderr)
        sys.exit(1)
    return token

def query_workflow_runs(repo: str, token: str, branch: Optional[str] = None, head_sha: Optional[str] = None) -> List[Dict[str, Any]]:
    """Queries the GitHub API for workflow runs of the handoff system."""
    api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    url = f"{api_url}/repos/{repo}/actions/workflows/handoff.yml/runs"
    
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "Handoff-Notes-Tool",
        "Authorization": f"token {token}"
    }
    
    params = {}
    if branch:
        params["branch"] = branch
    if head_sha:
        # Only full 40-char SHAs can be filtered via head_sha API parameter
        if len(head_sha) == 40:
            params["head_sha"] = head_sha
            
    response = requests.get(url, headers=headers, params=params, timeout=15)
    if response.status_code == 404:
        # Fallback to all actions runs if specific workflow is not found
        url = f"{api_url}/repos/{repo}/actions/runs"
        response = requests.get(url, headers=headers, params=params, timeout=15)
        
    if response.status_code != 200:
        print(f"Error: Failed to fetch workflow runs from GitHub API (HTTP {response.status_code}).", file=sys.stderr)
        print(f"Detail: {response.text}", file=sys.stderr)
        sys.exit(1)
        
    return response.json().get("workflow_runs", [])

def query_pull_requests(repo: str, token: str, branch: str) -> List[Dict[str, Any]]:
    """Queries the GitHub API for pull requests associated with a branch."""
    api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    url = f"{api_url}/repos/{repo}/pulls"
    
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "Handoff-Notes-Tool",
        "Authorization": f"token {token}"
    }
    
    params = {"state": "all", "per_page": 100}
    response = requests.get(url, headers=headers, params=params, timeout=15)
    if response.status_code != 200:
        print(f"Warning: Failed to fetch pull requests (HTTP {response.status_code}).", file=sys.stderr)
        return []
        
    prs = response.json()
    # Filter PRs where head branch is the current branch
    matched_prs = [pr for pr in prs if pr.get("head", {}).get("ref") == branch]
    # Sort by number descending (most recent first)
    matched_prs.sort(key=lambda x: x.get("number", 0), reverse=True)
    return matched_prs

def query_pull_request_by_number(repo: str, token: str, pr_number: int) -> Optional[Dict[str, Any]]:
    """Queries details of a specific pull request by number."""
    api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    url = f"{api_url}/repos/{repo}/pulls/{pr_number}"
    
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "Handoff-Notes-Tool",
        "Authorization": f"token {token}"
    }
    
    response = requests.get(url, headers=headers, timeout=15)
    if response.status_code != 200:
        print(f"Error: PR #{pr_number} not found (HTTP {response.status_code}).", file=sys.stderr)
        return None
    return response.json()

def query_repo_artifacts(repo: str, token: str) -> List[Dict[str, Any]]:
    """Queries all artifacts for the repository."""
    api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    url = f"{api_url}/repos/{repo}/actions/artifacts"
    
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "Handoff-Notes-Tool",
        "Authorization": f"token {token}"
    }
    
    response = requests.get(url, headers=headers, params={"per_page": 100}, timeout=15)
    if response.status_code != 200:
        return []
    return response.json().get("artifacts", [])

def get_run_artifacts(repo: str, token: str, run_id: int) -> List[Dict[str, Any]]:
    """Queries the artifacts for a specific workflow run."""
    api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    url = f"{api_url}/repos/{repo}/actions/runs/{run_id}/artifacts"
    
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "Handoff-Notes-Tool",
        "Authorization": f"token {token}"
    }
    
    response = requests.get(url, headers=headers, timeout=15)
    if response.status_code != 200:
        print(f"Warning: Failed to fetch artifacts for run {run_id} (HTTP {response.status_code}).", file=sys.stderr)
        return []
    return response.json().get("artifacts", [])

def download_and_extract_artifact(repo: str, token: str, artifact_id: int) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
    """Downloads the artifact ZIP, extracts handoff.json and handoff_context.json in-memory."""
    api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    url = f"{api_url}/repos/{repo}/actions/artifacts/{artifact_id}/zip"
    
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "Handoff-Notes-Tool",
        "Authorization": f"token {token}"
    }
    
    response = requests.get(url, headers=headers, allow_redirects=True, timeout=20)
    if response.status_code != 200:
        print(f"Error: Failed to download artifact (HTTP {response.status_code}).", file=sys.stderr)
        sys.exit(1)
        
    try:
        with zipfile.ZipFile(io.BytesIO(response.content)) as z:
            file_list = z.namelist()
            if "handoff.json" not in file_list:
                print("Error: handoff.json not found in downloaded artifact archive.", file=sys.stderr)
                sys.exit(1)
                
            handoff_bytes = z.read("handoff.json")
            handoff_data = json.loads(handoff_bytes.decode("utf-8"))
            
            context_data = None
            if "handoff_context.json" in file_list:
                context_bytes = z.read("handoff_context.json")
                context_data = json.loads(context_bytes.decode("utf-8"))
                
            return handoff_data, context_data
    except Exception as e:
        print(f"Error: Failed to unzip or parse artifact: {e}", file=sys.stderr)
        sys.exit(1)

def format_markdown(handoff_data: Dict[str, Any], commit_sha: str, branch_name: str) -> str:
    """Formats raw handoff JSON data into the required Markdown layout."""
    status = "Follow-up Required" if handoff_data.get("handoff_required") else "Follow-up Not Required"
    priority = handoff_data.get("priority", "LOW")
    summary = handoff_data.get("summary", "No summary provided.")
    
    def format_bullet_list(items: List[str]) -> str:
        if not items:
            return "- None"
        return "\n".join(f"- {item}" for item in items)
        
    completed = format_bullet_list(handoff_data.get("completed_work", []))
    unresolved = format_bullet_list(handoff_data.get("unresolved_work", []))
    risks = format_bullet_list(handoff_data.get("potential_risks", []))
    tests = format_bullet_list(handoff_data.get("tests_required", []))
    steps = format_bullet_list(handoff_data.get("next_steps", []))
    
    return f"""# AI Development Handoff

## Commit
{commit_sha[:7]}

## Branch
{branch_name}

## Status
{status}

## Summary
{summary}

## Completed Work
{completed}

## Unresolved Work
{unresolved}

## Potential Risks
{risks}

## Tests Required
{tests}

## Next Steps
{steps}

## Priority
{priority}
"""

def print_terminal_summary(handoff_data: Dict[str, Any], commit_sha: str, branch_name: str, saved_path: str) -> None:
    """Prints a concise text version of the handoff to the terminal."""
    status = "Follow-up Required" if handoff_data.get("handoff_required") else "Follow-up Not Required"
    priority = handoff_data.get("priority", "LOW")
    summary = handoff_data.get("summary", "No summary provided.")
    
    unresolved_items = handoff_data.get("unresolved_work", [])
    unresolved_str = "\n".join(f"- {item}" for item in unresolved_items) if unresolved_items else "- None"
    
    next_steps = handoff_data.get("next_steps", [])
    next_steps_str = "\n".join(f"{idx+1}. {item}" for idx, item in enumerate(next_steps)) if next_steps else "1. Review manually."
    
    print("==================================================")
    print("              AI DEVELOPMENT HANDOFF              ")
    print("==================================================")
    print()
    print(f"Commit: {commit_sha[:7]}")
    print(f"Branch: {branch_name}")
    print()
    print(f"Status: {status}")
    print(f"Priority: {priority}")
    print()
    print("Summary:")
    print(summary)
    print()
    print("Unresolved:")
    print(unresolved_str)
    print()
    print("Next Steps:")
    print(next_steps_str)
    print()
    print("==================================================")
    print()
    print("Saved to:")
    print(saved_path)

def process_workflow_run(run: Dict[str, Any], repo: str, token: str, branch_name: str) -> None:
    """Downloads the artifact for a workflow run, saves it, and prints the summary."""
    status = run.get("status")
    conclusion = run.get("conclusion")
    commit_sha = run.get("head_sha", "unknown")
    run_id = run.get("id")
    if not run_id:
        print("Error: Workflow run is missing an ID.", file=sys.stderr)
        sys.exit(1)
        
    if status in ["queued", "in_progress", "requested", "waiting", "pending"]:
        print(f"GitHub Actions run is still running (Status: {status}). Handoff is still being generated.")
        return
        
    if status == "completed" and conclusion not in ["success", "neutral"]:
        print(f"Error: Handoff workflow run {run_id} completed with status '{conclusion}'. Handoff was not generated successfully.", file=sys.stderr)
        sys.exit(1)
        
    # Get run artifacts
    artifacts = get_run_artifacts(repo, token, run_id)
    handoff_artifact = None
    for art in artifacts:
        if art.get("name") == "handoff-artifacts":
            handoff_artifact = art
            break
            
    if not handoff_artifact:
        print(f"Error: No 'handoff-artifacts' found for completed run {run_id} (commit {commit_sha[:7]}).", file=sys.stderr)
        sys.exit(1)
        
    # Download and extract
    handoff_data, _ = download_and_extract_artifact(repo, token, handoff_artifact["id"])
    
    # Format and save
    md_content = format_markdown(handoff_data, commit_sha, branch_name)
    os.makedirs("handoffs", exist_ok=True)
    saved_path = os.path.join("handoffs", f"handoff-{commit_sha[:7]}.md")
    with open(saved_path, "w", encoding="utf-8") as f:
        f.write(md_content)
        
    # Print to terminal
    print_terminal_summary(handoff_data, commit_sha, branch_name, saved_path)

def handle_latest(repo: str, token: str, branch_name: str, local_sha: str) -> None:
    """Handles retrieving the latest handoff for the current branch/PR."""
    print(f"Checking for PRs on branch: {branch_name}...")
    prs = query_pull_requests(repo, token, branch_name)
    
    target_sha = None
    source_type = ""
    
    if prs:
        # Case C: Prefer latest handoff associated with latest PR commit
        latest_pr = prs[0]
        target_sha = latest_pr.get("head", {}).get("sha")
        pr_num = latest_pr.get("number")
        print(f"Found active/recent PR #{pr_num} on branch {branch_name}. Target PR head commit: {target_sha[:7]}.")
        source_type = f"PR #{pr_num}"
    else:
        # Case D: Current branch has no PR -> use the latest push handoff (which is the latest local commit SHA)
        target_sha = local_sha
        print(f"No PRs found on branch {branch_name}. Target latest local commit: {target_sha[:7]}.")
        source_type = "latest commit"
        
    if not target_sha:
        print("Error: Could not determine target commit SHA for handoff retrieval.", file=sys.stderr)
        sys.exit(1)
        
    print(f"Retrieving handoff for {source_type} (Commit {target_sha[:7]})...")
    runs = query_workflow_runs(repo, token, branch=branch_name, head_sha=target_sha)
    
    # If no runs found by head_sha directly, try querying runs by branch and checking manually
    if not runs:
        all_branch_runs = query_workflow_runs(repo, token, branch=branch_name)
        runs = [r for r in all_branch_runs if r.get("head_sha") == target_sha]
        
    if not runs:
        print(f"Handoff is not available yet (no workflow run found for commit {target_sha[:7]} on GitHub).")
        return
        
    # Filter for the most relevant run (usually the latest run for this commit)
    # Sort runs by created_at descending
    runs.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    process_workflow_run(runs[0], repo, token, branch_name)

def handle_commit(repo: str, token: str, commit_sha: str, branch_name: str) -> None:
    """Handles retrieving handoff for a specific commit SHA (supports short SHAs)."""
    print(f"Retrieving handoff for commit {commit_sha[:7]}...")
    
    runs = []
    if len(commit_sha) == 40:
        runs = query_workflow_runs(repo, token, head_sha=commit_sha)
    else:
        # Match short SHA
        all_runs = query_workflow_runs(repo, token)
        runs = [r for r in all_runs if r.get("head_sha", "").startswith(commit_sha)]
        
    if not runs:
        print(f"Error: No workflow run found for commit {commit_sha}.", file=sys.stderr)
        sys.exit(1)
        
    runs.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    run = runs[0]
    # Use branch name from the run if local branch name is different/unknown
    resolved_branch = run.get("head_branch") or branch_name
    process_workflow_run(run, repo, token, resolved_branch)

def handle_pr(repo: str, token: str, pr_number: int) -> None:
    """Handles retrieving handoff for a specific PR number."""
    print(f"Retrieving handoff for PR #{pr_number}...")
    pr_data = query_pull_request_by_number(repo, token, pr_number)
    if not pr_data:
        sys.exit(1)
        
    pr_head_sha = pr_data.get("head", {}).get("sha")
    branch_name = pr_data.get("head", {}).get("ref", "unknown")
    if not pr_head_sha:
        print(f"Error: Could not retrieve head SHA for PR #{pr_number}.", file=sys.stderr)
        sys.exit(1)
        
    print(f"PR #{pr_number} head commit is {pr_head_sha[:7]}. Resolving runs...")
    runs = query_workflow_runs(repo, token, head_sha=pr_head_sha)
    if not runs:
        all_branch_runs = query_workflow_runs(repo, token, branch=branch_name)
        runs = [r for r in all_branch_runs if r.get("head_sha") == pr_head_sha]
        
    if not runs:
        print(f"Error: No workflow run found for PR #{pr_number} head commit {pr_head_sha[:7]}.", file=sys.stderr)
        sys.exit(1)
        
    runs.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    process_workflow_run(runs[0], repo, token, branch_name)

def handle_list(repo: str, token: str) -> None:
    """Lists available recent handoffs."""
    print(f"Fetching recent handoffs for repository {repo}...")
    runs = query_workflow_runs(repo, token)
    artifacts = query_repo_artifacts(repo, token)
    
    # Map run ID to artifact status
    artifact_run_ids = {art.get("workflow_run", {}).get("id") for art in artifacts if art.get("name") == "handoff-artifacts"}
    
    if not runs:
        print("No recent workflow runs found.")
        return
        
    print("\nAvailable Recent Handoffs:")
    print(f"{'Run ID':<12} | {'Commit':<8} | {'Branch':<25} | {'Status':<12} | {'Conclusion':<10} | {'Artifact':<8}")
    print("-" * 88)
    
    # Limit to 20 recent runs for readability
    for run in runs[:20]:
        run_id = run.get("id")
        commit_sha = run.get("head_sha", "")[:7]
        branch = run.get("head_branch", "unknown")
        # Truncate branch name if too long
        if len(branch) > 25:
            branch = branch[:22] + "..."
        status = run.get("status", "unknown")
        conclusion = run.get("conclusion") or "running"
        has_artifact = "Yes" if run_id in artifact_run_ids else "No"
        
        print(f"{run_id:<12} | {commit_sha:<8} | {branch:<25} | {status:<12} | {conclusion:<10} | {has_artifact:<8}")

def main(args: Optional[List[str]] = None) -> None:
    # Load .env file automatically from project root if it exists
    base_dir = os.path.dirname(os.path.abspath(__file__))
    env_path = os.path.join(base_dir, ".env")
    if os.path.exists(env_path):
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        k, v = k.strip(), v.strip().strip('"').strip("'")
                        if k and k not in os.environ:
                            os.environ[k] = v
        except Exception as env_err:
            print(f"Warning: Failed to read .env file at {env_path}: {env_err}", file=sys.stderr)

    parser = argparse.ArgumentParser(description="AI Development Handoff Notes Tool")
    
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--latest", action="store_true", help="Retrieve the latest relevant handoff for the current branch/PR")
    group.add_argument("--commit", type=str, help="Retrieve handoff for a specific commit SHA")
    group.add_argument("--pr", type=int, help="Retrieve latest handoff for a specific PR number")
    group.add_argument("--list", action="store_true", help="List available recent handoffs")
    
    parsed_args = parser.parse_args(args)
    
    # 1. Get Git metadata
    repo, branch_name, local_sha, author = get_git_metadata()
    
    print("--------------------------------------------------")
    print("AI Development Handoff Retrieval Tool")
    print("--------------------------------------------------")
    if repo:
        print(f"Repository: {repo}")
    if branch_name:
        print(f"Branch:     {branch_name}")
    if local_sha:
        print(f"Commit:     {local_sha[:7]}")
    if author:
        print(f"Author:     {author}")
    print("--------------------------------------------------")
    
    if not repo:
        print("Error: Could not detect the Git repository. Ensure you are running this from a Git repository root.", file=sys.stderr)
        sys.exit(1)
        
    # 2. Get Token
    token = get_github_token()
    
    # 3. Dispatch based on CLI arguments
    if parsed_args.list:
        handle_list(repo, token)
    elif parsed_args.commit:
        handle_commit(repo, token, parsed_args.commit, branch_name or "unknown")
    elif parsed_args.pr:
        handle_pr(repo, token, parsed_args.pr)
    else:
        # Default behavior: equivalent to --latest
        if not branch_name or not local_sha:
            print("Error: Could not auto-detect branch or local commit SHA.", file=sys.stderr)
            sys.exit(1)
        handle_latest(repo, token, branch_name, local_sha)

if __name__ == "__main__":
    main()
