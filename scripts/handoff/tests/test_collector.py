"""
scripts/handoff/tests/test_collector.py
---------------------------------------
Unit tests for HandoffContextCollector.
Tests push/PR events, file status classifications, diff extraction, API fallbacks,
and large diff truncation logic.
"""

import os
import json
import unittest
from unittest.mock import patch, MagicMock, mock_open
from scripts.handoff.collector import HandoffContextCollector

class TestHandoffContextCollector(unittest.TestCase):
    def setUp(self):
        # Sample payloads
        self.push_payload = {
            "ref": "refs/heads/feature-branch",
            "before": "oldsha1234567890abcdef1234567890abcdef",
            "after": "newsha1234567890abcdef1234567890abcdef",
            "repository": {
                "full_name": "Viji2511/far-away-hackathon"
            },
            "pusher": {
                "name": "test-pusher"
            },
            "head_commit": {
                "id": "newsha1234567890abcdef1234567890abcdef",
                "message": "feat: optimized route calculations",
                "author": {
                    "username": "test-author",
                    "name": "Test Author"
                }
            }
        }

        self.pr_payload = {
            "number": 42,
            "pull_request": {
                "number": 42,
                "title": "Optimized fire response calculations",
                "body": "This PR optimizes Dijkstra lookup and conforms travel times.",
                "head": {
                    "ref": "feature-branch",
                    "sha": "newsha1234567890abcdef1234567890abcdef",
                    "repo": {
                        "full_name": "Viji2511/far-away-hackathon"
                    }
                },
                "base": {
                    "ref": "main",
                    "sha": "oldsha1234567890abcdef1234567890abcdef"
                },
                "user": {
                    "login": "pr-author"
                }
            },
            "repository": {
                "full_name": "Viji2511/far-away-hackathon"
            }
        }

        self.compare_api_response = {
            "files": [
                {"filename": "added_file.py", "status": "added"},
                {"filename": "modified_file.py", "status": "modified"},
                {"filename": "deleted_file.py", "status": "removed"},
                {"filename": "renamed_file.py", "status": "renamed"}
            ]
        }
        
        self.raw_diff_response = (
            "diff --git a/modified_file.py b/modified_file.py\n"
            "--- a/modified_file.py\n"
            "+++ b/modified_file.py\n"
            "@@ -1,3 +1,4 @@\n"
            " def test():\n"
            "-    pass\n"
            "+    print('optimized')\n"
        )

    @patch("os.path.exists", return_value=True)
    def test_push_event_parsing(self, mock_exists):
        """Tests that a push event payload is correctly parsed into HandoffContext schema."""
        mock_payload_str = json.dumps(self.push_payload)
        
        with patch("builtins.open", mock_open(read_data=mock_payload_str)):
            collector = HandoffContextCollector(
                event_name="push",
                event_path="/fake/path/event.json",
                github_token="fake_token"
            )
            
            # Mock the git/API collectors to focus on event metadata parsing
            collector._collect_via_api = MagicMock(return_value={
                "changed_files": [], "additions": [], "modifications": [], "deletions": [], "diff": ""
            })
            
            context = collector.collect_context()
            
            self.assertEqual(context["repository"], "Viji2511/far-away-hackathon")
            self.assertEqual(context["event_type"], "push")
            self.assertEqual(context["commit"], "newsha1234567890abcdef1234567890abcdef")
            self.assertEqual(context["author"], "test-author")
            self.assertEqual(context["branch"], "feature-branch")
            self.assertEqual(context["commit_message"], "feat: optimized route calculations")
            self.assertIsNone(context["pr_number"])

    @patch("os.path.exists", return_value=True)
    def test_pr_event_parsing(self, mock_exists):
        """Tests that a pull request event payload is correctly parsed into HandoffContext schema."""
        mock_payload_str = json.dumps(self.pr_payload)
        
        with patch("builtins.open", mock_open(read_data=mock_payload_str)):
            collector = HandoffContextCollector(
                event_name="pull_request",
                event_path="/fake/path/event.json",
                github_token="fake_token"
            )
            
            # Mock the git/API collectors and commit message fetcher
            collector._collect_via_api = MagicMock(return_value={
                "changed_files": [], "additions": [], "modifications": [], "deletions": [], "diff": ""
            })
            collector._run_git_command = MagicMock(return_value="commit message from git log")
            
            context = collector.collect_context()
            
            self.assertEqual(context["repository"], "Viji2511/far-away-hackathon")
            self.assertEqual(context["event_type"], "pull_request")
            self.assertEqual(context["commit"], "newsha1234567890abcdef1234567890abcdef")
            self.assertEqual(context["author"], "pr-author")
            self.assertEqual(context["branch"], "feature-branch")
            self.assertEqual(context["pr_number"], 42)
            self.assertEqual(context["pr_title"], "Optimized fire response calculations")
            self.assertEqual(context["pr_description"], "This PR optimizes Dijkstra lookup and conforms travel times.")
            self.assertEqual(context["base_branch"], "main")
            self.assertEqual(context["head_branch"], "feature-branch")
            self.assertEqual(context["commit_message"], "commit message from git log")

    @patch("os.path.exists", return_value=True)
    @patch("requests.get")
    def test_changed_files_and_diff_via_api(self, mock_get, mock_exists):
        """Tests file classification and diff extraction using GitHub REST API."""
        mock_payload_str = json.dumps(self.pr_payload)
        
        def get_side_effect(url, headers=None, timeout=None):
            resp = MagicMock()
            resp.status_code = 200
            if "commits/newsha" in url:
                resp.json.return_value = {"commit": {"message": "PR head commit message"}}
            elif "compare" in url:
                if headers and headers.get("Accept") == "application/vnd.github.diff":
                    resp.text = self.raw_diff_response
                else:
                    resp.json.return_value = self.compare_api_response
            return resp
            
        mock_get.side_effect = get_side_effect
        
        with patch("builtins.open", mock_open(read_data=mock_payload_str)):
            collector = HandoffContextCollector(
                event_name="pull_request",
                event_path="/fake/path/event.json",
                github_token="fake_token"
            )
            collector._run_git_command = MagicMock(return_value="")
            
            context = collector.collect_context()
            
            # Verify file extractions
            self.assertEqual(len(context["changed_files"]), 4)
            self.assertIn("added_file.py", context["additions"])
            self.assertIn("modified_file.py", context["modifications"])
            self.assertIn("renamed_file.py", context["modifications"]) # renamed counts as modification
            self.assertIn("deleted_file.py", context["deletions"])
            
            # Verify diff
            self.assertEqual(context["diff"], self.raw_diff_response)

    @patch("os.path.exists", return_value=True)
    def test_changed_files_and_diff_via_git_fallback(self, mock_exists):
        """Tests that local git commands are run when GITHUB_TOKEN is absent."""
        mock_payload_str = json.dumps(self.push_payload)
        
        def git_side_effect(args):
            if "rev-parse" in args:
                return "newsha1234567890abcdef1234567890abcdef"
            elif "--name-status" in args:
                return "A\tadded_file_local.py\nM\tmodified_file_local.py\nD\tdeleted_file_local.py"
            elif "diff" in args:
                return "local unified git diff string"
            return ""
        
        with patch("builtins.open", mock_open(read_data=mock_payload_str)):
            collector = HandoffContextCollector(
                event_name="push",
                event_path="/fake/path/event.json",
                github_token=None # No token -> triggers local git
            )
            collector._run_git_command = MagicMock(side_effect=git_side_effect)
            
            context = collector.collect_context()
            
            self.assertEqual(len(context["changed_files"]), 3)
            self.assertIn("added_file_local.py", context["additions"])
            self.assertIn("modified_file_local.py", context["modifications"])
            self.assertIn("deleted_file_local.py", context["deletions"])
            self.assertEqual(context["diff"], "local unified git diff string")

    @patch("os.path.exists", return_value=True)
    @patch("requests.get")
    def test_associated_pr_searched_for_push(self, mock_get, mock_exists):
        """Tests that a push event queries API for associated PRs and populates them if found."""
        mock_payload_str = json.dumps(self.push_payload)
        
        def get_side_effect(url, headers=None, timeout=None):
            resp = MagicMock()
            resp.status_code = 200
            if "pulls" in url:
                resp.json.return_value = [{
                    "number": 99,
                    "title": "Associated PR for Push",
                    "body": "PR body markdown description",
                    "base": {"ref": "main"},
                    "head": {"ref": "feature-branch"}
                }]
            elif "compare" in url:
                if headers and headers.get("Accept") == "application/vnd.github.diff":
                    resp.text = ""
                else:
                    resp.json.return_value = {"files": []}
            return resp
            
        mock_get.side_effect = get_side_effect
        
        with patch("builtins.open", mock_open(read_data=mock_payload_str)):
            collector = HandoffContextCollector(
                event_name="push",
                event_path="/fake/path/event.json",
                github_token="fake_token"
            )
            collector._run_git_command = MagicMock(return_value="")
            
            context = collector.collect_context()
            
            # Verify PR metadata was retrieved from commits pulls API
            self.assertEqual(context["pr_number"], 99)
            self.assertEqual(context["pr_title"], "Associated PR for Push")
            self.assertEqual(context["pr_description"], "PR body markdown description")

    def test_large_diff_handling(self):
        """Tests that excessively large diffs are truncated safely and a warning is appended."""
        collector = HandoffContextCollector(max_diff_chars=12)
        
        large_diff = "line1\nline2\nline3\nline4\n"
        truncated = collector._truncate_diff(large_diff)
        
        # Verify it truncated at a newline and appended warning
        self.assertTrue(truncated.startswith("line1\nline2"))
        self.assertIn("[Diff truncated: exceeded maximum limit of 12 characters", truncated)

    @patch("os.path.exists", return_value=True)
    @patch("requests.get")
    def test_api_failure_fallback_to_git(self, mock_get, mock_exists):
        """Tests that when the API fails with an exception, the collector falls back to git."""
        mock_payload_str = json.dumps(self.pr_payload)
        
        # API throws connection error
        mock_get.side_effect = Exception("API connection timed out")
        
        def git_side_effect(args):
            if "log" in args:
                return "feat: mock commit msg"
            elif "--name-status" in args:
                return "M\tfile_from_git.py"
            elif "diff" in args:
                return "git diff content fallback"
            return ""
            
        with patch("builtins.open", mock_open(read_data=mock_payload_str)):
            collector = HandoffContextCollector(
                event_name="pull_request",
                event_path="/fake/path/event.json",
                github_token="fake_token"
            )
            collector._run_git_command = MagicMock(side_effect=git_side_effect)
            
            context = collector.collect_context()
            
            # Verify it fell back and extracted from git
            self.assertEqual(context["changed_files"], ["file_from_git.py"])
            self.assertEqual(context["diff"], "git diff content fallback")

    @patch("os.path.exists", return_value=True)
    @patch("requests.get")
    def test_complete_api_and_git_failure(self, mock_get, mock_exists):
        """Tests that if both API and Git fallback fail, it constructs context gracefully without crashing."""
        mock_payload_str = json.dumps(self.push_payload)
        
        mock_get.side_effect = Exception("API offline")
        
        with patch("builtins.open", mock_open(read_data=mock_payload_str)):
            collector = HandoffContextCollector(
                event_name="push",
                event_path="/fake/path/event.json",
                github_token="fake_token"
            )
            collector._run_git_command = MagicMock(side_effect=Exception("Git not installed"))
            
            # Should run to completion without throwing
            context = collector.collect_context()
            
            self.assertEqual(context["changed_files"], [])
            self.assertIn("Error: Could not retrieve diff", context["diff"])

if __name__ == "__main__":
    unittest.main()
