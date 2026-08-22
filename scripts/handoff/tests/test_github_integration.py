"""
scripts/handoff/tests/test_github_integration.py
------------------------------------------------
Unit tests for GitHubIntegration API client.
Tests comment publishing (creation, updates, idempotency with HTML comments),
issue reporting (creation, duplicate prevention, and toggles).
"""

import os
import json
import unittest
from unittest.mock import patch, MagicMock
from scripts.handoff.github_integration import GitHubIntegration

class TestGitHubIntegration(unittest.TestCase):
    def setUp(self):
        self.handoff_note = {
            "handoff_required": True,
            "summary": "Socket updates remain pending.",
            "changes": ["Modified road_network.py"],
            "completed_work": ["Dijkstra routing cache"],
            "unresolved_work": ["Wire cache updates"],
            "potential_risks": ["Stale cache"],
            "tests_required": ["Verify speed metrics"],
            "next_steps": ["Mount cache triggers"],
            "recommended_owner": "backend-lead",
            "priority": "MEDIUM"
        }

    @patch("requests.get")
    @patch("requests.post")
    def test_publish_pr_comment_new(self, mock_post, mock_get):
        """Tests that a new comment is posted if no existing comment contains the AI marker."""
        # Mock GET to return empty list (no comments)
        mock_get_resp = MagicMock()
        mock_get_resp.status_code = 200
        mock_get_resp.json.return_value = []
        mock_get.return_value = mock_get_resp

        # Mock POST to succeed
        mock_post_resp = MagicMock()
        mock_post_resp.status_code = 201
        mock_post.return_value = mock_post_resp

        integration = GitHubIntegration(token="fake_token")
        result = integration.publish_pr_comment("owner/repo", 42, self.handoff_note)

        self.assertTrue(result)
        mock_post.assert_called_once()
        self.assertIn("issues/42/comments", mock_post.call_args[0][0])
        payload = mock_post.call_args[1]["json"]
        self.assertIn("<!-- AI-HANDOFF -->", payload["body"])
        self.assertIn("🤖 AI DEVELOPMENT HANDOFF", payload["body"])

    @patch("requests.get")
    @patch("requests.patch")
    def test_publish_pr_comment_update(self, mock_patch, mock_get):
        """Tests that an existing comment is updated (PATCH) if it contains the AI marker."""
        # Mock GET to return comment containing the marker
        mock_get_resp = MagicMock()
        mock_get_resp.status_code = 200
        mock_get_resp.json.return_value = [
            {"id": 1234, "body": "some comment"},
            {"id": 5678, "body": "🤖 AI DEVELOPMENT HANDOFF\n<!-- AI-HANDOFF -->\nold summary"}
        ]
        mock_get.return_value = mock_get_resp

        # Mock PATCH to succeed
        mock_patch_resp = MagicMock()
        mock_patch_resp.status_code = 200
        mock_patch.return_value = mock_patch_resp

        integration = GitHubIntegration(token="fake_token")
        result = integration.publish_pr_comment("owner/repo", 42, self.handoff_note)

        self.assertTrue(result)
        mock_patch.assert_called_once()
        self.assertIn("issues/comments/5678", mock_patch.call_args[0][0])
        payload = mock_patch.call_args[1]["json"]
        self.assertIn("Socket updates remain pending", payload["body"])

    @patch("requests.get")
    @patch("requests.post")
    def test_publish_pr_comment_merged_header(self, mock_post, mock_get):
        """Tests that commenting on a merged PR appends the MERGED header indicator."""
        mock_get_resp = MagicMock()
        mock_get_resp.status_code = 200
        mock_get_resp.json.return_value = []
        mock_get.return_value = mock_get_resp

        mock_post_resp = MagicMock()
        mock_post_resp.status_code = 201
        mock_post.return_value = mock_post_resp

        integration = GitHubIntegration(token="fake_token")
        result = integration.publish_pr_comment("owner/repo", 42, self.handoff_note, is_merged=True)

        self.assertTrue(result)
        payload = mock_post.call_args[1]["json"]
        self.assertIn("Status: PR Merged (Final Handoff)", payload["body"])

    @patch.dict(os.environ, {"CREATE_FOLLOWUP_ISSUES": "true"})
    @patch("requests.get")
    @patch("requests.post")
    def test_create_followup_issue_new(self, mock_post, mock_get):
        """Tests that a new follow-up issue is created when unresolved tasks exist and no duplicate exists."""
        # Mock GET issues list to return empty (no duplicates)
        mock_get_resp = MagicMock()
        mock_get_resp.status_code = 200
        mock_get_resp.json.return_value = []
        mock_get.return_value = mock_get_resp

        # Mock POST issue to succeed
        mock_post_resp = MagicMock()
        mock_post_resp.status_code = 201
        mock_post.return_value = mock_post_resp

        integration = GitHubIntegration(token="fake_token")
        result = integration.create_followup_issue("owner/repo", 42, "Socket integration", self.handoff_note)

        self.assertTrue(result)
        mock_post.assert_called_once()
        self.assertIn("issues", mock_post.call_args[0][0])
        payload = mock_post.call_args[1]["json"]
        self.assertEqual(payload["title"], "[AI Follow-up] Handoff for PR #42: Socket integration")
        self.assertIn("Unresolved Work", payload["body"])
        self.assertIn("Suggested Owner", payload["body"])

    @patch.dict(os.environ, {"CREATE_FOLLOWUP_ISSUES": "true"})
    @patch("requests.get")
    @patch("requests.post")
    def test_create_followup_issue_duplicate_prevented(self, mock_post, mock_get):
        """Tests that creating a follow-up issue is skipped if an issue with the same title already exists."""
        # Mock GET issues to return an issue with the same title
        mock_get_resp = MagicMock()
        mock_get_resp.status_code = 200
        mock_get_resp.json.return_value = [
            {"id": 999, "title": "[AI Follow-up] Handoff for PR #42: Socket integration"}
        ]
        mock_get.return_value = mock_get_resp

        integration = GitHubIntegration(token="fake_token")
        result = integration.create_followup_issue("owner/repo", 42, "Socket integration", self.handoff_note)

        # Should skip and return False
        self.assertFalse(result)
        mock_post.assert_not_called()

    @patch.dict(os.environ, {"CREATE_FOLLOWUP_ISSUES": "false"})
    @patch("requests.post")
    def test_create_followup_issue_disabled(self, mock_post):
        """Tests that no issue is created when CREATE_FOLLOWUP_ISSUES is set to false."""
        integration = GitHubIntegration(token="fake_token")
        result = integration.create_followup_issue("owner/repo", 42, "Socket integration", self.handoff_note)

        self.assertFalse(result)
        mock_post.assert_not_called()

    @patch.dict(os.environ, {"CREATE_FOLLOWUP_ISSUES": "true"})
    @patch("requests.post")
    def test_create_followup_no_unresolved_skipped(self, mock_post):
        """Tests that issue creation is skipped if handoff is not required or unresolved tasks list is empty."""
        handoff_clean = self.handoff_note.copy()
        handoff_clean["handoff_required"] = False
        handoff_clean["unresolved_work"] = []

        integration = GitHubIntegration(token="fake_token")
        result = integration.create_followup_issue("owner/repo", 42, "Clean PR", handoff_clean)

        self.assertFalse(result)
        mock_post.assert_not_called()

if __name__ == "__main__":
    unittest.main()
