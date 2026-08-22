"""
scripts/handoff/tests/test_llm_service.py
-----------------------------------------
Unit tests for LLMService.
Tests valid/invalid responses, missing fields, timeouts, API failures,
diff prioritization, and completion prioritization states.
"""

import unittest
from scripts.handoff.llm_service import LLMService, HandoffContextSchema, HandoffResponseSchema, prioritize_and_truncate_diff

class TestLLMService(unittest.TestCase):
    def setUp(self):
        # Base context schema for tests
        self.context_dict = {
            "repository": "Viji2511/far-away-hackathon",
            "event_type": "push",
            "commit": "mocksha12345",
            "author": "tester",
            "branch": "main",
            "pr_number": None,
            "pr_title": None,
            "pr_description": None,
            "base_branch": None,
            "head_branch": None,
            "changed_files": ["main.py"],
            "additions": [],
            "modifications": ["main.py"],
            "deletions": [],
            "diff": "dummy diff data",
            "commit_message": "docs: update comments"
        }

    def test_valid_llm_response(self):
        """Tests that a valid response from the provider is correctly parsed and returned."""
        result = LLMService.generate_handoff(
            context_dict=self.context_dict,
            model="mock",
            api_key=None
        )
        
        # Verify schema validation passed and returned correct fields
        self.assertTrue(isinstance(result, dict))
        self.assertIn("handoff_required", result)
        self.assertIn("summary", result)
        self.assertIn("changes", result)
        self.assertIn("completed_work", result)
        self.assertIn("unresolved_work", result)
        self.assertIn("potential_risks", result)
        self.assertIn("tests_required", result)
        self.assertIn("next_steps", result)
        self.assertIn("recommended_owner", result)
        self.assertIn("priority", result)

    def test_invalid_llm_response(self):
        """Tests that when the provider returns invalid JSON, the service fails gracefully with fallback."""
        ctx = self.context_dict.copy()
        ctx["commit_message"] = "test: trigger invalid json response"
        
        result = LLMService.generate_handoff(
            context_dict=ctx,
            model="mock",
            api_key=None
        )
        
        # Should return fallback response instead of raising validation error
        self.assertFalse(result["handoff_required"])
        self.assertEqual(result["priority"], "LOW")
        self.assertIn("AI Handoff Generation failed", result["summary"])
        self.assertIn("AI Service Failure", result["potential_risks"][0])

    def test_missing_fields_validation(self):
        """Tests that missing required schema fields cause fallback to trigger."""
        ctx = self.context_dict.copy()
        # In mock provider, 'invalid json' returns dict without required fields, trigger validation error
        ctx["commit_message"] = "test: trigger invalid json response"
        
        result = LLMService.generate_handoff(
            context_dict=ctx,
            model="mock"
        )
        
        # Verify fallback is returned
        self.assertEqual(result["priority"], "LOW")
        self.assertIn("AI Handoff Generation failed", result["summary"])

    def test_api_failure_handling(self):
        """Tests that API connection failure is caught and falls back gracefully."""
        ctx = self.context_dict.copy()
        ctx["commit_message"] = "test: trigger api failure"
        
        result = LLMService.generate_handoff(
            context_dict=ctx,
            model="mock"
        )
        
        self.assertFalse(result["handoff_required"])
        self.assertIn("AI Handoff Generation failed", result["summary"])

    def test_timeout_handling(self):
        """Tests that API timeout is caught and falls back gracefully."""
        ctx = self.context_dict.copy()
        ctx["commit_message"] = "test: trigger timeout"
        
        result = LLMService.generate_handoff(
            context_dict=ctx,
            model="mock"
        )
        
        self.assertFalse(result["handoff_required"])
        self.assertIn("AI Handoff Generation failed", result["summary"])

    def test_large_context_prioritization(self):
        """Tests that diff truncation prioritizes python/config code files over lockfiles."""
        large_diff = (
            "diff --git a/package-lock.json b/package-lock.json\n"
            "--- a/package-lock.json\n"
            "+++ b/package-lock.json\n"
            "@@ -1,5 +1,5 @@\n"
            " {\n"
            "-  \"name\": \"frontend\",\n"
            "+  \"name\": \"frontend-updated\",\n"
            " }\n"
            "diff --git a/main.py b/main.py\n"
            "--- a/main.py\n"
            "+++ b/main.py\n"
            "@@ -10,3 +10,4 @@\n"
            " def main():\n"
            "+    print('caching initialized')\n"
            "     return\n"
        )
        
        # Limit total characters to 150.
        # main.py length is ~130 chars, package-lock.json is ~140 chars.
        # Prioritization should keep main.py and discard package-lock.json.
        truncated = prioritize_and_truncate_diff(large_diff, max_chars=160)
        
        # Verify main.py diff was kept, package-lock.json was discarded
        self.assertIn("main.py", truncated)
        self.assertIn("caching initialized", truncated)
        self.assertNotIn("frontend-updated", truncated)
        self.assertIn("Diff truncated: the following 1 files were excluded", truncated)
        self.assertIn("package-lock.json", truncated)

    def test_fully_completed_change(self):
        """Tests handoff generation for a fully completed change (should not require handoff)."""
        ctx = self.context_dict.copy()
        ctx["commit_message"] = "feat: fully implement PPO training dashboard"
        
        result = LLMService.generate_handoff(
            context_dict=ctx,
            model="mock"
        )
        
        self.assertFalse(result["handoff_required"])
        self.assertEqual(result["priority"], "LOW")
        self.assertEqual(len(result["unresolved_work"]), 0)

    def test_partially_completed_change(self):
        """Tests handoff generation for a partially completed change (should require medium handoff)."""
        ctx = self.context_dict.copy()
        ctx["commit_message"] = "feat: implement caching, needs integration with socket loops"
        
        result = LLMService.generate_handoff(
            context_dict=ctx,
            model="mock"
        )
        
        self.assertTrue(result["handoff_required"])
        self.assertEqual(result["priority"], "MEDIUM")
        self.assertIn("backend-lead", result["recommended_owner"])
        self.assertTrue(len(result["unresolved_work"]) > 0)

    def test_clearly_unresolved_change(self):
        """Tests handoff generation for an unresolved or broken change (should require high handoff)."""
        ctx = self.context_dict.copy()
        ctx["commit_message"] = "broken: training loss is exploding, clearly unresolved"
        
        result = LLMService.generate_handoff(
            context_dict=ctx,
            model="mock"
        )
        
        self.assertTrue(result["handoff_required"])
        self.assertEqual(result["priority"], "HIGH")
        self.assertIn("ml-researcher", result["recommended_owner"])
        self.assertTrue(len(result["unresolved_work"]) > 0)

if __name__ == "__main__":
    unittest.main()
