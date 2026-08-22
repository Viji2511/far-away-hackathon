"""
scripts/handoff/cli.py
---------------------------
CLI entry point for running the handoff context collection and generating handoff notes.
Writes both context and handoff JSON files, and logs the result summary.
"""

import os
import sys

# Add the project root to sys.path to resolve scripts imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import json
import argparse
import requests
from scripts.handoff.collector import HandoffContextCollector

def parse_args():
    parser = argparse.ArgumentParser(description="Collect and normalize git/GitHub changes for AI Handoff.")
    parser.add_argument(
        "-o", "--output-context",
        default="handoff_context.json",
        help="Path where the generated HandoffContext JSON will be written (default: handoff_context.json)"
    )
    # Add alias --output for backward compatibility
    parser.add_argument(
        "--output",
        help="Deprecated alias for --output-context"
    )
    parser.add_argument(
        "-d", "--output-handoff",
        default="handoff.json",
        help="Path where the generated structured Handoff JSON will be written (default: handoff.json)"
    )
    parser.add_argument(
        "-a", "--api-url",
        help="Endpoint of the running Handoff API service. If provided, context is POSTed there. Otherwise generated locally."
    )
    parser.add_argument(
        "-e", "--event-name",
        help="Override GITHUB_EVENT_NAME. By default, reads GITHUB_EVENT_NAME from env."
    )
    parser.add_argument(
        "-p", "--event-path",
        help="Override GITHUB_EVENT_PATH. By default, reads GITHUB_EVENT_PATH from env."
    )
    parser.add_argument(
        "-m", "--max-diff-chars",
        type=int,
        default=100000,
        help="Limit on the number of characters in the diff text (default: 100000)"
    )
    return parser.parse_args()

def main():
    args = parse_args()
    context_path_str = args.output or args.output_context

    print("==================================================")
    print("      Starting Handoff Context Collector          ")
    print("==================================================")

    # Instantiate collector
    collector = HandoffContextCollector(
        event_name=args.event_name,
        event_path=args.event_path,
        max_diff_chars=args.max_diff_chars
    )

    # Collect context
    try:
        context = collector.collect_context()
    except Exception as e:
        print(f"CRITICAL ERROR: Failed to collect handoff context: {e}", file=sys.stderr)
        sys.exit(1)

    # Sanitize / ensure secrets aren't in output (basic sanity checks)
    for key, value in context.items():
        if isinstance(value, str) and ("ghp_" in value or "github_pat_" in value):
            print(f"WARNING: Sensitive token detected and masked in field '{key}'!", file=sys.stderr)
            context[key] = "[MASKED SECRET]"

    # Write context to file
    output_context_path = os.path.abspath(context_path_str)
    try:
        with open(output_context_path, "w", encoding="utf-8") as f:
            json.dump(context, f, indent=2, ensure_ascii=False)
        print(f"HandoffContext successfully written to: {output_context_path}")
    except Exception as e:
        print(f"CRITICAL ERROR: Failed to write context JSON to {output_context_path}: {e}", file=sys.stderr)
        sys.exit(1)

    # Generate handoff
    handoff_data = None
    if args.api_url:
        print(f"POSTing HandoffContext to API: {args.api_url}")
        try:
            resp = requests.post(args.api_url, json=context, timeout=35)
            if resp.status_code == 200:
                handoff_data = resp.json()
                print("Successfully generated handoff via API service.")
            else:
                print(f"Warning: API server returned status {resp.status_code}: {resp.text}. Falling back to local generation...")
        except Exception as e:
            print(f"Warning: Failed to reach API service: {e}. Falling back to local generation...")

    if not handoff_data:
        print("Generating Handoff Note locally (direct LLM integration)...")
        try:
            from scripts.handoff.llm_service import LLMService
            handoff_data = LLMService.generate_handoff(context)
        except Exception as e:
            print(f"Error: Direct handoff generation failed: {e}. Using fallback...")
            handoff_data = {
                "handoff_required": False,
                "summary": "AI Handoff Generation failed during fallback execution.",
                "changes": [],
                "completed_work": [],
                "unresolved_work": [],
                "potential_risks": ["Failure in local handoff runtime."],
                "tests_required": [],
                "next_steps": ["Verify manually."],
                "recommended_owner": None,
                "priority": "LOW"
            }
    # Save to history if generated locally
    # (If generated via API, the API server handles persistence)
    if not args.api_url or not handoff_data or "failed during fallback" in handoff_data.get("summary", ""):
        try:
            from scripts.handoff.history import save_to_history
            save_to_history(context, handoff_data)
        except Exception as hist_err:
            print(f"Warning: Failed to save handoff to local history: {hist_err}")

    # Trigger GitHub integrations if event is a Pull Request
    is_pr = (context.get("event_type") == "pull_request") or (context.get("pr_number") is not None)
    pr_number = context.get("pr_number")
    if is_pr and pr_number:
        repo = context.get("repository")
        pr_title = context.get("pr_title")
        
        # Check merge status from event payload
        is_merged = False
        if collector.payload and "pull_request" in collector.payload:
            is_merged = collector.payload.get("pull_request", {}).get("merged", False)
            
        print(f"Triggering GitHub integration for PR #{pr_number} (Merged: {is_merged})...")
        try:
            from scripts.handoff.github_integration import GitHubIntegration
            integration = GitHubIntegration()
            integration.publish_pr_comment(repo, pr_number, handoff_data, is_merged=is_merged)
            integration.create_followup_issue(repo, pr_number, pr_title, handoff_data)
        except Exception as gh_err:
            print(f"Warning: GitHub integration failed: {gh_err}. Continuing since this is non-blocking.")

    # Write handoff to file
    output_handoff_path = os.path.abspath(args.output_handoff)
    try:
        with open(output_handoff_path, "w", encoding="utf-8") as f:
            json.dump(handoff_data, f, indent=2, ensure_ascii=False)
        print(f"Structured Handoff note written to: {output_handoff_path}")
    except Exception as e:
        print(f"CRITICAL ERROR: Failed to write handoff JSON to {output_handoff_path}: {e}", file=sys.stderr)
        sys.exit(1)

    # Output details summary to console
    print("\n---------------- Handoff Summary ----------------")
    print(f"Repository:       {context.get('repository')}")
    print(f"Event:            {context.get('event_type')}")
    print(f"Branch:           {context.get('branch')}")
    print(f"Commit SHA:       {context.get('commit')}")
    
    print("\n[AI Handoff Analysis]")
    print(f"Handoff Required: {handoff_data.get('handoff_required')}")
    print(f"Priority:         {handoff_data.get('priority')}")
    print(f"Summary:          {handoff_data.get('summary')}")
    
    print(f"Completed Tasks:  {len(handoff_data.get('completed_work', []))}")
    for item in handoff_data.get('completed_work', []):
        print(f"  * [x] {item}")
        
    print(f"Unresolved Tasks: {len(handoff_data.get('unresolved_work', []))}")
    for item in handoff_data.get('unresolved_work', []):
        print(f"  * [ ] {item}")
        
    print(f"Next Steps:       {len(handoff_data.get('next_steps', []))}")
    for item in handoff_data.get('next_steps', []):
        print(f"  * -> {item}")
        
    if handoff_data.get('recommended_owner'):
        print(f"Recommended Owner:{handoff_data.get('recommended_owner')}")
        
    print("-------------------------------------------------")
    print("Handoff system execution complete.")

if __name__ == "__main__":
    main()
