"""
scripts/handoff/tests/test_notes.py
-----------------------------------
Unit tests for the developer-facing handoff retrieval tool notes.py.
Mocks all GitHub REST API queries, local Git commands, and file operations.
"""

import os
import sys
import unittest
import json
import zipfile
import io
from unittest.mock import patch, MagicMock, mock_open

# Resolve imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

import notes

class TestNotes(unittest.TestCase):
    def setUp(self):
        self.mock_handoff_json = {
            "handoff_required": True,
            "summary": "Completed core feature work.",
            "completed_work": ["Task 1", "Task 2"],
            "unresolved_work": ["Task 3"],
            "potential_risks": ["Risk A"],
            "tests_required": ["Test B"],
            "next_steps": ["Step 1", "Step 2"],
            "recommended_owner": "developer-name",
            "priority": "MEDIUM"
        }
        # Build mock ZIP content containing handoff.json
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as z:
            z.writestr("handoff.json", json.dumps(self.mock_handoff_json))
            z.writestr("handoff_context.json", json.dumps({"test_context": True}))
        self.mock_zip_content = zip_buffer.getvalue()

    @patch("notes.get_github_token", return_value="fake_token")
    @patch("notes.get_git_metadata")
    @patch("notes.query_pull_requests")
    @patch("notes.query_workflow_runs")
    @patch("notes.get_run_artifacts")
    @patch("notes.download_and_extract_artifact")
    @patch("os.makedirs")
    @patch("builtins.open", new_callable=mock_open)
    @patch("notes.print_terminal_summary")
    def test_latest_handoff_retrieval_pr_branch(self, mock_print, mock_file, mock_makedirs, mock_download, mock_artifacts, mock_runs, mock_prs, mock_meta, mock_token):
        """Tests latest retrieval on a branch that has a Pull Request."""
        mock_meta.return_value = ("owner/repo", "feature/CI-CD", "local_sha_111", "author")
        mock_prs.return_value = [
            {"number": 42, "head": {"sha": "pr_head_sha_222", "ref": "feature/CI-CD"}}
        ]
        mock_runs.return_value = [
            {"id": 1001, "status": "completed", "conclusion": "success", "head_sha": "pr_head_sha_222", "created_at": "2026-08-22T20:00:00Z"}
        ]
        mock_artifacts.return_value = [
            {"id": 99, "name": "handoff-artifacts"}
        ]
        mock_download.return_value = (self.mock_handoff_json, {})

        # Run notes.py logic for latest
        notes.handle_latest("owner/repo", "fake_token", "feature/CI-CD", "local_sha_111")

        # Verify target SHA was the PR head SHA (pr_head_sha_222)
        mock_runs.assert_any_call("owner/repo", "fake_token", branch="feature/CI-CD", head_sha="pr_head_sha_222")
        mock_download.assert_called_once_with("owner/repo", "fake_token", 99)
        mock_file.assert_called_once_with(os.path.join("handoffs", "handoff-pr_head.md"), "w", encoding="utf-8")
        mock_print.assert_called_once()

    @patch("notes.get_github_token", return_value="fake_token")
    @patch("notes.get_git_metadata")
    @patch("notes.query_pull_requests", return_value=[])
    @patch("notes.query_workflow_runs")
    @patch("notes.get_run_artifacts")
    @patch("notes.download_and_extract_artifact")
    @patch("os.makedirs")
    @patch("builtins.open", new_callable=mock_open)
    @patch("notes.print_terminal_summary")
    def test_latest_handoff_retrieval_no_pr_branch(self, mock_print, mock_file, mock_makedirs, mock_download, mock_artifacts, mock_runs, mock_prs, mock_meta, mock_token):
        """Tests latest retrieval on a branch with no PR (uses latest local push/commit)."""
        mock_meta.return_value = ("owner/repo", "feature/no-pr", "local_sha_111", "author")
        mock_runs.return_value = [
            {"id": 1001, "status": "completed", "conclusion": "success", "head_sha": "local_sha_111", "created_at": "2026-08-22T20:00:00Z"}
        ]
        mock_artifacts.return_value = [
            {"id": 99, "name": "handoff-artifacts"}
        ]
        mock_download.return_value = (self.mock_handoff_json, {})

        notes.handle_latest("owner/repo", "fake_token", "feature/no-pr", "local_sha_111")

        mock_runs.assert_any_call("owner/repo", "fake_token", branch="feature/no-pr", head_sha="local_sha_111")
        mock_download.assert_called_once_with("owner/repo", "fake_token", 99)
        mock_file.assert_called_once_with(os.path.join("handoffs", "handoff-local_s.md"), "w", encoding="utf-8")
        mock_print.assert_called_once()

    @patch("notes.get_github_token", return_value="fake_token")
    @patch("notes.query_workflow_runs")
    @patch("notes.get_run_artifacts")
    @patch("notes.download_and_extract_artifact")
    @patch("os.makedirs")
    @patch("builtins.open", new_callable=mock_open)
    @patch("notes.print_terminal_summary")
    def test_commit_specific_retrieval(self, mock_print, mock_file, mock_makedirs, mock_download, mock_artifacts, mock_runs, mock_token):
        """Tests retrieval for a specific commit SHA (full SHA and short SHA match)."""
        # 1. Test full 40-character SHA
        full_sha = "a" * 40
        mock_runs.return_value = [
            {"id": 1002, "status": "completed", "conclusion": "success", "head_sha": full_sha, "head_branch": "main"}
        ]
        mock_artifacts.return_value = [{"id": 100, "name": "handoff-artifacts"}]
        mock_download.return_value = (self.mock_handoff_json, {})

        notes.handle_commit("owner/repo", "fake_token", full_sha, "main")
        mock_runs.assert_any_call("owner/repo", "fake_token", head_sha=full_sha)
        mock_file.assert_called_with(os.path.join("handoffs", "handoff-aaaaaaa.md"), "w", encoding="utf-8")

        # 2. Test short SHA matching
        short_sha = "b" * 7
        mock_runs.return_value = [
            {"id": 1003, "status": "completed", "conclusion": "success", "head_sha": "bbbbbbbbccccccccddddddddeeeeeeeeffffffff", "head_branch": "dev"}
        ]
        notes.handle_commit("owner/repo", "fake_token", short_sha, "unknown")
        # Ensure we fetched all runs to perform manual matching on short SHA
        mock_runs.assert_any_call("owner/repo", "fake_token")
        mock_file.assert_called_with(os.path.join("handoffs", "handoff-bbbbbbb.md"), "w", encoding="utf-8")

    @patch("notes.get_github_token", return_value="fake_token")
    @patch("notes.query_pull_request_by_number")
    @patch("notes.query_workflow_runs")
    @patch("notes.get_run_artifacts")
    @patch("notes.download_and_extract_artifact")
    @patch("os.makedirs")
    @patch("builtins.open", new_callable=mock_open)
    @patch("notes.print_terminal_summary")
    def test_pr_specific_retrieval(self, mock_print, mock_file, mock_makedirs, mock_download, mock_artifacts, mock_runs, mock_pr_by_num, mock_token):
        """Tests retrieval for a specific PR number."""
        mock_pr_by_num.return_value = {
            "number": 99,
            "head": {"sha": "pr_head_sha_99", "ref": "feature/test-pr"}
        }
        mock_runs.return_value = [
            {"id": 1004, "status": "completed", "conclusion": "success", "head_sha": "pr_head_sha_99"}
        ]
        mock_artifacts.return_value = [{"id": 101, "name": "handoff-artifacts"}]
        mock_download.return_value = (self.mock_handoff_json, {})

        notes.handle_pr("owner/repo", "fake_token", 99)
        mock_pr_by_num.assert_called_once_with("owner/repo", "fake_token", 99)
        mock_runs.assert_any_call("owner/repo", "fake_token", head_sha="pr_head_sha_99")
        mock_file.assert_called_with(os.path.join("handoffs", "handoff-pr_head.md"), "w", encoding="utf-8")

    @patch("notes.query_workflow_runs", return_value=[])
    @patch("builtins.print")
    def test_no_handoff_available(self, mock_print, mock_runs):
        """Tests that notes.py reports when a handoff is not yet available on GitHub."""
        notes.handle_latest("owner/repo", "fake_token", "feature/no-run", "some_sha_123")
        # Check printed message (the SHA gets truncated to 7 chars: some_sh)
        mock_print.assert_any_call("Handoff is not available yet (no workflow run found for commit some_sh on GitHub).")

    @patch("notes.query_workflow_runs")
    @patch("builtins.print")
    def test_workflow_still_running(self, mock_print, mock_runs):
        """Tests that notes.py detects when the Actions workflow is still running."""
        mock_runs.return_value = [
            {"id": 1005, "status": "in_progress", "head_sha": "running_sha_123"}
        ]
        notes.handle_latest("owner/repo", "fake_token", "feature/running", "running_sha_123")
        mock_print.assert_any_call("GitHub Actions run is still running (Status: in_progress). Handoff is still being generated.")

    @patch.dict(os.environ, {}, clear=True)
    @patch("builtins.print")
    def test_invalid_github_token(self, mock_print):
        """Tests that notes.py exits with a clear error if GITHUB_TOKEN is not configured."""
        with self.assertRaises(SystemExit):
            notes.get_github_token()
        # Verify output message contains token error
        calls = [call[0][0] for call in mock_print.call_args_list if call[0]]
        self.assertTrue(any("Error: GITHUB_TOKEN environment variable is not set." in c for c in calls))

    @patch("notes.get_git_metadata", return_value=(None, "main", "sha", "author"))
    @patch("builtins.print")
    def test_invalid_repository(self, mock_print, mock_meta):
        """Tests that notes.py exits if it cannot detect the Git repository."""
        with self.assertRaises(SystemExit):
            notes.main([])
        calls = [call[0][0] for call in mock_print.call_args_list if call[0]]
        self.assertTrue(any("Error: Could not detect the Git repository." in c for c in calls))

    @patch("requests.get")
    @patch("builtins.print")
    def test_github_api_failure(self, mock_print, mock_get):
        """Tests behavior when the GitHub API returns an error status (e.g. 500)."""
        mock_resp = MagicMock()
        mock_resp.status_code = 500
        mock_resp.text = "Internal Server Error"
        mock_get.return_value = mock_resp

        with self.assertRaises(SystemExit):
            notes.query_workflow_runs("owner/repo", "fake_token")
        calls = [call[0][0] for call in mock_print.call_args_list if call[0]]
        self.assertTrue(any("Error: Failed to fetch workflow runs from GitHub API (HTTP 500)." in c for c in calls))

    @patch("requests.get")
    @patch("builtins.print")
    def test_artifact_download_failure(self, mock_print, mock_get):
        """Tests behavior when downloading the artifact ZIP fails."""
        mock_resp = MagicMock()
        mock_resp.status_code = 404
        mock_resp.text = "Not Found"
        mock_get.return_value = mock_resp

        with self.assertRaises(SystemExit):
            notes.download_and_extract_artifact("owner/repo", "fake_token", 999)
        calls = [call[0][0] for call in mock_print.call_args_list if call[0]]
        self.assertTrue(any("Error: Failed to download artifact (HTTP 404)." in c for c in calls))

if __name__ == "__main__":
    unittest.main()
