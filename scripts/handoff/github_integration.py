"""
scripts/handoff/github_integration.py
-------------------------------------
GitHub REST API integration helper module.
Handles idempotent PR commenting (using <!-- AI-HANDOFF --> marker) and
duplicate-free follow-up issue creation for unresolved handoff tasks.
"""

import os
import json
import requests
from typing import Dict, Any, List, Optional

# -- Formatters ----------------------------------------------------------------

def format_pr_comment(handoff: Dict[str, Any], is_merged: bool = False) -> str:
    """Formats a handoff note dict into GitHub pull request markdown."""
    summary = handoff.get("summary", "No summary provided.")
    handoff_req = "Yes" if handoff.get("handoff_required") else "No"
    priority = handoff.get("priority", "LOW")
    owner = handoff.get("recommended_owner") or "None"
    
    completed = "\n".join(f"- [x] {item}" for item in handoff.get("completed_work", [])) or "- None"
    unresolved = "\n".join(f"- [ ] {item}" for item in handoff.get("unresolved_work", [])) or "- None"
    risks = "\n".join(f"- {item}" for item in handoff.get("potential_risks", [])) or "- None"
    tests = "\n".join(f"- {item}" for item in handoff.get("tests_required", [])) or "- None"
    steps = "\n".join(f"{idx+1}. {item}" for idx, item in enumerate(handoff.get("next_steps", []))) or "1. Review manually."

    status_text = "PR Merged (Final Handoff)" if is_merged else f"Follow-up {'Required' if handoff.get('handoff_required') else 'Not Required'}"

    return (
        f"🤖 AI DEVELOPMENT HANDOFF\n\n"
        f"<!-- AI-HANDOFF -->\n\n"
        f"### Status: {status_text}\n"
        f"- **Handoff Required**: {handoff_req}\n"
        f"- **Priority**: {priority}\n"
        f"- **Suggested Owner**: {owner}\n\n"
        f"### Summary\n"
        f"{summary}\n\n"
        f"### Completed Work\n"
        f"{completed}\n\n"
        f"### Unresolved Work\n"
        f"{unresolved}\n\n"
        f"### Potential Risks\n"
        f"{risks}\n\n"
        f"### Tests Required\n"
        f"{tests}\n\n"
        f"### Recommended Next Steps\n"
        f"{steps}\n"
    )

def format_issue_body(repo: str, pr_number: Optional[int], pr_title: Optional[str], handoff: Dict[str, Any]) -> str:
    """Formats an issue body markdown for unresolved follow-up tasks."""
    summary = handoff.get("summary", "No summary provided.")
    priority = handoff.get("priority", "LOW")
    owner = handoff.get("recommended_owner") or "None"
    
    unresolved = "\n".join(f"- [ ] {item}" for item in handoff.get("unresolved_work", [])) or "- None"
    risks = "\n".join(f"- {item}" for item in handoff.get("potential_risks", [])) or "- None"
    steps = "\n".join(f"{idx+1}. {item}" for idx, item in enumerate(handoff.get("next_steps", []))) or "1. Review manually."
    
    pr_link = f"https://github.com/{repo}/pull/{pr_number}" if pr_number else "N/A"
    pr_ref = f"#{pr_number} - {pr_title}" if pr_number else "N/A"

    return (
        f"### Source PR\n"
        f"- **Link**: {pr_link}\n"
        f"- **Reference**: {pr_ref}\n\n"
        f"### Summary\n"
        f"{summary}\n\n"
        f"### Unresolved Work\n"
        f"{unresolved}\n\n"
        f"### Recommended Next Steps\n"
        f"{steps}\n\n"
        f"### Potential Risks\n"
        f"{risks}\n\n"
        f"### Suggested Owner\n"
        f"{owner}\n\n"
        f"### Priority\n"
        f"{priority}\n"
    )

# -- GitHub REST Clients -------------------------------------------------------

class GitHubIntegration:
    def __init__(self, token: Optional[str] = None):
        self.token = token or os.environ.get("GITHUB_TOKEN")
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Handoff-CI-Agent"
        }
        if self.token:
            self.headers["Authorization"] = f"token {self.token}"

    def publish_pr_comment(self, repo: str, pr_number: int, handoff_note: Dict[str, Any], is_merged: bool = False) -> bool:
        """Publishes or updates the structured AI handoff note comment on a pull request."""
        if not self.token:
            print("[GitHubIntegration] Skipping PR comment: GITHUB_TOKEN environment variable not set.")
            return False

        comment_body = format_pr_comment(handoff_note, is_merged=is_merged)
        
        # 1. Fetch comments list to find existing AI comments
        list_url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
        print(f"[GitHubIntegration] Fetching PR comments: GET {list_url}")
        
        try:
            response = requests.get(list_url, headers=self.headers, timeout=15)
            if response.status_code != 200:
                print(f"[GitHubIntegration] Warning: Failed to retrieve PR comments ({response.status_code}): {response.text}")
                return False
                
            comments = response.json()
        except Exception as e:
            print(f"[GitHubIntegration] Error listing PR comments: {e}")
            return False

        # 2. Check for matching comment with our HTML marker
        existing_comment_id = None
        for comment in comments:
            body = comment.get("body", "")
            if "<!-- AI-HANDOFF -->" in body:
                existing_comment_id = comment.get("id")
                break

        # 3. Create or update comment
        if existing_comment_id:
            update_url = f"https://api.github.com/repos/{repo}/issues/comments/{existing_comment_id}"
            print(f"[GitHubIntegration] Updating existing comment: PATCH {update_url}")
            try:
                res = requests.patch(update_url, headers=self.headers, json={"body": comment_body}, timeout=15)
                if res.status_code == 200:
                    print(f"[GitHubIntegration] Successfully updated PR handoff comment #{existing_comment_id}")
                    return True
                else:
                    print(f"[GitHubIntegration] Warning: Failed to update comment ({res.status_code}): {res.text}")
                    return False
            except Exception as e:
                print(f"[GitHubIntegration] Error updating comment: {e}")
                return False
        else:
            create_url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
            print(f"[GitHubIntegration] Posting new PR comment: POST {create_url}")
            try:
                res = requests.post(create_url, headers=self.headers, json={"body": comment_body}, timeout=15)
                if res.status_code == 201:
                    print("[GitHubIntegration] Successfully created PR handoff comment.")
                    return True
                else:
                    print(f"[GitHubIntegration] Warning: Failed to create comment ({res.status_code}): {res.text}")
                    return False
            except Exception as e:
                print(f"[GitHubIntegration] Error creating comment: {e}")
                return False

    def create_followup_issue(self, repo: str, pr_number: Optional[int], pr_title: Optional[str], handoff_note: Dict[str, Any]) -> bool:
        """Creates a new follow-up issue on GitHub for unresolved tasks if configured."""
        
        # Check configuration
        create_enabled = os.environ.get("CREATE_FOLLOWUP_ISSUES", "false").lower() == "true"
        if not create_enabled:
            print("[GitHubIntegration] Skipping follow-up issue: CREATE_FOLLOWUP_ISSUES is not enabled (set to false).")
            return False

        # Validate unresolved work exists
        unresolved = handoff_note.get("unresolved_work", [])
        handoff_req = handoff_note.get("handoff_required", False)
        if not handoff_req or not unresolved:
            print("[GitHubIntegration] Skipping follow-up issue: No unresolved work or handoff not required.")
            return False

        if not self.token:
            print("[GitHubIntegration] Skipping follow-up issue: GITHUB_TOKEN environment variable not set.")
            return False

        # 1. Establish Title and check for duplicates
        issue_title = f"[AI Follow-up] Handoff for PR #{pr_number}" if pr_number else "[AI Follow-up] Handoff Tasks"
        if pr_title:
            issue_title += f": {pr_title}"

        # Get existing issues to verify duplicate-free creation
        list_url = f"https://api.github.com/repos/{repo}/issues?state=all&labels=ai-handoff"
        print(f"[GitHubIntegration] Fetching existing issues for duplicate check: GET {list_url}")
        
        try:
            response = requests.get(list_url, headers=self.headers, timeout=15)
            if response.status_code == 200:
                issues = response.json()
                for issue in issues:
                    if issue.get("title") == issue_title:
                        print(f"[GitHubIntegration] Skipping follow-up issue: Issue '{issue_title}' already exists.")
                        return False
            else:
                print(f"[GitHubIntegration] Warning: Failed to fetch issues ({response.status_code}): {response.text}. Attempting creation anyway...")
        except Exception as e:
            print(f"[GitHubIntegration] Error fetching existing issues: {e}. Proceeding with creation...")

        # 2. Build issue body and submit
        issue_body = format_issue_body(repo, pr_number, pr_title, handoff_note)
        create_url = f"https://api.github.com/repos/{repo}/issues"
        payload = {
            "title": issue_title,
            "body": issue_body,
            "labels": ["ai-handoff", "follow-up"]
        }
        
        print(f"[GitHubIntegration] Creating follow-up issue: POST {create_url}")
        try:
            res = requests.post(create_url, headers=self.headers, json=payload, timeout=15)
            if res.status_code == 201:
                created_issue = res.json()
                print(f"[GitHubIntegration] Successfully created follow-up issue: {created_issue.get('html_url')}")
                return True
            else:
                print(f"[GitHubIntegration] Warning: Failed to create issue ({res.status_code}): {res.text}")
                return False
        except Exception as e:
            print(f"[GitHubIntegration] Error creating follow-up issue: {e}")
            return False
