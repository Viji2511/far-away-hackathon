"""
scripts/handoff/history.py
--------------------------
Lightweight persistence module for handoff history.
Saves and retrieves handoff notes to logs/handoff_history.json.
"""

import os
import json
from datetime import datetime
from typing import Dict, Any, List, Optional

def get_history_file_path(custom_path: Optional[str] = None) -> str:
    """Resolves the history JSON file path, ensuring directory structure exists."""
    if custom_path:
        return custom_path
    
    # Default to base_dir/logs/handoff_history.json
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    logs_dir = os.path.join(base_dir, "logs")
    os.makedirs(logs_dir, exist_ok=True)
    return os.path.join(logs_dir, "handoff_history.json")

def save_to_history(
    context: Dict[str, Any],
    handoff: Dict[str, Any],
    custom_path: Optional[str] = None
) -> bool:
    """Appends a new generated handoff note to the history logs."""
    history_file = get_history_file_path(custom_path)
    
    # Load existing history
    history = get_history(history_file)
    
    # Construct history entry
    entry = {
        "pr_number": context.get("pr_number"),
        "commit": context.get("commit"),
        "timestamp": datetime.now().isoformat(),
        "branch": context.get("branch"),
        "author": context.get("author"),
        "commit_message": context.get("commit_message"),
        "pr_title": context.get("pr_title"),
        "handoff_result": handoff
    }
    
    # Append and save
    history.append(entry)
    
    try:
        with open(history_file, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
        print(f"[History] Handoff saved to history: {history_file}")
        return True
    except Exception as e:
        print(f"[History] Error writing handoff history to {history_file}: {e}")
        return False

def get_history(custom_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Loads all saved handoff entries from the history file."""
    history_file = get_history_file_path(custom_path)
    
    if not os.path.exists(history_file):
        return []
        
    try:
        with open(history_file, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:
                return []
            return json.loads(content)
    except Exception as e:
        print(f"[History] Error reading handoff history from {history_file}: {e}")
        return []
