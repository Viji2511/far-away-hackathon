"""
scripts/handoff/llm_service.py
---------------------------
Service for generating software development handoff notes using LLMs.
Supports schema-enforced structured outputs (Gemini & OpenAI), safe context
truncation/prioritization, and fallback error handling.
"""

import os
import json
import re
import requests
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

# -- Request / Response Schemas --------------------------------------------------

class HandoffContextSchema(BaseModel):
    repository: str
    event_type: str
    commit: str
    author: str
    branch: str
    pr_number: Optional[int] = None
    pr_title: Optional[str] = None
    pr_description: Optional[str] = None
    base_branch: Optional[str] = None
    head_branch: Optional[str] = None
    changed_files: List[str]
    additions: List[str]
    modifications: List[str]
    deletions: List[str]
    diff: str
    commit_message: str

class HandoffResponseSchema(BaseModel):
    handoff_required: bool = Field(
        description="Whether a handoff is required for another developer to follow up or take over this task."
    )
    summary: str = Field(
        description="A concise executive summary of the changes and current task status."
    )
    changes: List[str] = Field(
        description="List of specific code/architectural changes implemented."
    )
    completed_work: List[str] = Field(
        description="List of tasks that have been fully implemented, tested, and resolved."
    )
    unresolved_work: List[str] = Field(
        description="List of tasks that remain pending, incomplete, or require follow-up work."
    )
    potential_risks: List[str] = Field(
        description="Potential risks, edge cases, breaking changes, or issues introduced."
    )
    tests_required: List[str] = Field(
        description="Tests (manual or automated) required to verify the changes."
    )
    next_steps: List[str] = Field(
        description="Clear, actionable next steps for the next developer."
    )
    recommended_owner: Optional[str] = Field(
        default=None,
        description="Suggested developer or role to assign the follow-up work, if identifiable."
    )
    priority: str = Field(
        description="Handoff priority level. Must be one of: LOW, MEDIUM, HIGH."
    )

# -- System Prompt -------------------------------------------------------------

SYSTEM_PROMPT = """You are a SOFTWARE ENGINEERING HANDOFF ASSISTANT.
Your task is to analyze the repository context, commit history, and code diff to generate a structured software engineering handoff note.

Strict Rules:
- Analyze only the supplied repository context, changes, and diff.
- Do not invent facts, features, or behaviors.
- Do not claim that something is broken unless there is direct evidence (e.g., failing tests in logs, syntax errors).
- Clearly distinguish completed work from unresolved/pending work.
- Identify likely follow-up work based on the diff and context.
- If information is unavailable for any field, explicitly state that it is unavailable.
- Do not make assumptions about business requirements.
- Do not expose any secrets, API keys, or credentials.
- Do not include any natural language explanation, preamble, or markdown formatting outside the requested JSON.
- Return only the required structured JSON output conforming to the schema.
"""

# -- Provider Interfaces -------------------------------------------------------

class LLMProvider:
    def generate(self, system_prompt: str, user_prompt: str, timeout: int) -> Dict[str, Any]:
        raise NotImplementedError()

class GeminiProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model
        
    def generate(self, system_prompt: str, user_prompt: str, timeout: int) -> Dict[str, Any]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        headers = {"Content-Type": "application/json"}
        
        # Define Gemini JSON Schema constraints
        schema = {
            "type": "OBJECT",
            "properties": {
                "handoff_required": {"type": "BOOLEAN"},
                "summary": {"type": "STRING"},
                "changes": {"type": "ARRAY", "items": {"type": "STRING"}},
                "completed_work": {"type": "ARRAY", "items": {"type": "STRING"}},
                "unresolved_work": {"type": "ARRAY", "items": {"type": "STRING"}},
                "potential_risks": {"type": "ARRAY", "items": {"type": "STRING"}},
                "tests_required": {"type": "ARRAY", "items": {"type": "STRING"}},
                "next_steps": {"type": "ARRAY", "items": {"type": "STRING"}},
                "recommended_owner": {"type": "STRING", "nullable": True},
                "priority": {"type": "STRING", "enum": ["LOW", "MEDIUM", "HIGH"]}
            },
            "required": [
                "handoff_required", "summary", "changes", "completed_work",
                "unresolved_work", "potential_risks", "tests_required", "next_steps", "priority"
            ]
        }
        
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": f"{system_prompt}\n\n{user_prompt}"}
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": schema,
                "temperature": 0.1
            }
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=timeout)
        if response.status_code != 200:
            raise RuntimeError(f"Gemini API returned status {response.status_code}: {response.text}")
            
        data = response.json()
        try:
            text_response = data["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text_response)
        except (KeyError, IndexError) as e:
            raise ValueError(f"Malformed response structure from Gemini API: {data}") from e

class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model
        
    def generate(self, system_prompt: str, user_prompt: str, timeout: int) -> Dict[str, Any]:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # OpenAI strict schema format
        schema = {
            "name": "handoff_response",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "handoff_required": {"type": "boolean"},
                    "summary": {"type": "string"},
                    "changes": {"type": "array", "items": {"type": "string"}},
                    "completed_work": {"type": "array", "items": {"type": "string"}},
                    "unresolved_work": {"type": "array", "items": {"type": "string"}},
                    "potential_risks": {"type": "array", "items": {"type": "string"}},
                    "tests_required": {"type": "array", "items": {"type": "string"}},
                    "next_steps": {"type": "array", "items": {"type": "string"}},
                    "recommended_owner": {"type": ["string", "null"]},
                    "priority": {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH"]}
                },
                "required": [
                    "handoff_required", "summary", "changes", "completed_work",
                    "unresolved_work", "potential_risks", "tests_required", "next_steps", "recommended_owner", "priority"
                ],
                "additionalProperties": False
            }
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": schema
            },
            "temperature": 0.1
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=timeout)
        if response.status_code != 200:
            raise RuntimeError(f"OpenAI API returned status {response.status_code}: {response.text}")
            
        data = response.json()
        try:
            text_response = data["choices"][0]["message"]["content"]
            return json.loads(text_response)
        except (KeyError, IndexError) as e:
            raise ValueError(f"Malformed response structure from OpenAI API: {data}") from e

class MockProvider(LLMProvider):
    def __init__(self, model_name: str):
        self.model_name = model_name

    def generate(self, system_prompt: str, user_prompt: str, timeout: int) -> Dict[str, Any]:
        # Handle specific test triggers in mock prompt text
        if "timeout" in user_prompt:
            raise requests.exceptions.Timeout("Mock API timeout exceeded")
        elif "api failure" in user_prompt:
            raise RuntimeError("Mock API connection refused")
        elif "invalid json" in user_prompt:
            # Return raw dict but we simulate string parse error elsewhere or return corrupt fields
            return {"malformed": "json"}

        # Custom mock content logic based on user commit message indicators
        if "fully completed" in user_prompt or "fully implement" in user_prompt:
            return {
                "handoff_required": False,
                "summary": "Completed integration of routing components successfully.",
                "changes": ["Modified road_network.py and app.py to finalize caching."],
                "completed_work": ["Dijkstra query caching", "Memory mapping tests"],
                "unresolved_work": [],
                "potential_risks": [],
                "tests_required": ["Local network simulator run"],
                "next_steps": [],
                "recommended_owner": None,
                "priority": "LOW"
            }
        elif "partially completed" in user_prompt or "needs integration" in user_prompt:
            return {
                "handoff_required": True,
                "summary": "FastAPI caching was added, but the websocket integration remains pending.",
                "changes": ["Added lru_cache for routing in data/road_network.py."],
                "completed_work": ["Dijkstra routing cache calibration"],
                "unresolved_work": ["Wire cache updates to active socket loops"],
                "potential_risks": ["Stale cache in fast-moving simulation rounds"],
                "tests_required": ["Verify websocket packet speed metrics"],
                "next_steps": ["Mount road cache triggers in interface/app.py step loops"],
                "recommended_owner": "backend-lead",
                "priority": "MEDIUM"
            }
        elif "clearly unresolved" in user_prompt or "broken" in user_prompt:
            return {
                "handoff_required": True,
                "summary": "Attempted to fix PPO training constraints, but agent reward convergence broke.",
                "changes": ["Modified reward penalty rates in optimization/dispatch_optimizer.py."],
                "completed_work": [],
                "unresolved_work": ["Fix negative reward explosion", "Calibrate learning steps"],
                "potential_risks": ["RL Agent could dispatch appliances in infinite circular paths"],
                "tests_required": ["Execute training script main.py for 500 episodes"],
                "next_steps": ["Analyze overrides.jsonl feedback integration", "Debug reward scaling"],
                "recommended_owner": "ml-researcher",
                "priority": "HIGH"
            }
            
        # Default mock response
        return {
            "handoff_required": True,
            "summary": "Changes made to repository features. Manual review recommended.",
            "changes": ["Updated project files"],
            "completed_work": ["Initial file modifications"],
            "unresolved_work": ["Review updates for code coverage"],
            "potential_risks": ["Standard deployment verification required"],
            "tests_required": ["Execute local tests"],
            "next_steps": ["Merge changes to main branch"],
            "recommended_owner": None,
            "priority": "LOW"
        }

# -- Diff Prioritizer & Truncator ----------------------------------------------

def prioritize_and_truncate_diff(diff_text: str, max_chars: int = 40000) -> str:
    """Prioritizes code files over lockfiles/logs and truncates unified diffs to fit token limits."""
    if not diff_text or len(diff_text) <= max_chars:
        return diff_text

    # Split the unified diff by 'diff --git ' lines to isolate file diff blocks
    file_diffs = re.split(r"^(diff --git .*)$", diff_text, flags=re.MULTILINE)
    
    chunks = []
    i = 0
    while i < len(file_diffs):
        if i == 0:
            if file_diffs[i].strip():
                chunks.append(("", file_diffs[i]))
            i += 1
        else:
            header = file_diffs[i]
            body = file_diffs[i+1] if i + 1 < len(file_diffs) else ""
            chunks.append((header, body))
            i += 2

    # Prioritization: High (1) = code/configs, Medium (2) = other files, Low (3) = lockfiles
    def get_priority(header: str) -> int:
        header_lower = header.lower()
        if any(lock in header_lower for lock in ["package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock"]):
            return 3
        if any(ext in header_lower for ext in [".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".json", ".yml", ".yaml", ".ini", ".toml"]):
            return 1
        return 2

    # Stable sorting: High priority first
    chunks.sort(key=lambda x: get_priority(x[0]))

    constructed_diff = []
    current_len = 0
    excluded_files = []

    for header, body in chunks:
        chunk_text = f"{header}\n{body}" if header else body
        if current_len + len(chunk_text) <= max_chars:
            constructed_diff.append(chunk_text)
            current_len += len(chunk_text)
        else:
            match = re.search(r"b/(.+)$", header)
            filename = match.group(1) if match else "unknown file"
            excluded_files.append(filename)

    result = "\n".join(constructed_diff)
    if excluded_files:
        result += (
            f"\n\n... [Diff truncated: the following {len(excluded_files)} files "
            f"were excluded to fit model context limits: {', '.join(excluded_files)}] ..."
        )
        
    return result

# -- LLM Service Interface -----------------------------------------------------

class LLMService:
    @classmethod
    def generate_handoff(
        cls,
        context_dict: Dict[str, Any],
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: int = 30
    ) -> Dict[str, Any]:
        """Validates incoming context, runs it through the selected LLM provider, and enforces structured fallback."""
        
        # Load .env file automatically from project root if it exists
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
                print(f"[LLMService] Warning: Failed to read .env file at {env_path}: {env_err}")

        # Read defaults from environment if missing
        model = model or os.environ.get("LLM_MODEL")
        api_key = api_key or os.environ.get("LLM_API_KEY")

        # Basic fallback responses
        fallback_no_api_key = {
            "handoff_required": False,
            "summary": "AI Handoff Generation skipped: LLM_API_KEY environment variable is not configured.",
            "changes": [],
            "completed_work": [],
            "unresolved_work": [],
            "potential_risks": ["AI Service Configuration Missing: Unable to analyze changes."],
            "tests_required": [],
            "next_steps": ["Review changes manually in git log."],
            "recommended_owner": None,
            "priority": "LOW"
        }

        fallback_error_response = {
            "handoff_required": False,
            "summary": "AI Handoff Generation failed due to service timeout, invalid output, or API error.",
            "changes": [],
            "completed_work": [],
            "unresolved_work": [],
            "potential_risks": ["AI Service Failure: Verification required."],
            "tests_required": [],
            "next_steps": ["Verify changes and compile task lists manually."],
            "recommended_owner": None,
            "priority": "LOW"
        }

        # Resolve provider
        provider: LLMProvider
        
        if not model or model.lower() == "mock":
            print("[LLMService] Using Mock LLM Provider.")
            provider = MockProvider(model_name="mock")
        elif not api_key:
            print("[LLMService] Warning: LLM_API_KEY is not configured. Failing gracefully with fallback response.")
            return fallback_no_api_key
        elif "gemini" in model.lower():
            print(f"[LLMService] Using Gemini LLM Provider ({model}).")
            provider = GeminiProvider(api_key=api_key, model=model)
        elif "gpt" in model.lower() or "o1" in model.lower() or "openai" in model.lower():
            print(f"[LLMService] Using OpenAI LLM Provider ({model}).")
            provider = OpenAIProvider(api_key=api_key, model=model)
        else:
            # Fallback to Gemini default if unrecognized
            print(f"[LLMService] Unrecognized model family '{model}', defaulting to Gemini provider.")
            provider = GeminiProvider(api_key=api_key, model=model)

        # 1. Truncate and prioritize context diff
        original_diff = context_dict.get("diff", "")
        # Limit the prompt diff component to 40K characters to safeguard LLM context window limits
        prioritized_diff = prioritize_and_truncate_diff(original_diff, max_chars=40000)

        # 2. Construct prompt details
        user_prompt = (
            f"Please generate a structured handoff note for this change:\n\n"
            f"Repository: {context_dict.get('repository')}\n"
            f"Branch: {context_dict.get('branch')}\n"
            f"Commit SHA: {context_dict.get('commit')}\n"
            f"Author: {context_dict.get('author')}\n"
            f"Commit Message: {context_dict.get('commit_message')}\n"
            f"PR Title: {context_dict.get('pr_title') or 'N/A'}\n"
            f"PR Description: {context_dict.get('pr_description') or 'N/A'}\n"
            f"Base Branch: {context_dict.get('base_branch') or 'N/A'}\n"
            f"Head Branch: {context_dict.get('head_branch') or 'N/A'}\n\n"
            f"Changed Files List:\n{json.dumps(context_dict.get('changed_files', []), indent=2)}\n\n"
            f"Added Files:\n{json.dumps(context_dict.get('additions', []), indent=2)}\n\n"
            f"Modified Files:\n{json.dumps(context_dict.get('modifications', []), indent=2)}\n\n"
            f"Deleted Files:\n{json.dumps(context_dict.get('deletions', []), indent=2)}\n\n"
            f"Unified Diff Code:\n{prioritized_diff}\n"
        )

        # 3. Call LLM provider and handle errors gracefully
        try:
            raw_response = provider.generate(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=user_prompt,
                timeout=timeout
            )
            
            # Validate structure using Pydantic schema
            validated = HandoffResponseSchema(**raw_response)
            
            # Return validated dictionary
            if hasattr(validated, "model_dump"):
                return validated.model_dump()
            return validated.dict()
            
        except Exception as e:
            print(f"[LLMService] Error during handoff generation: {e}")
            # If the response fails Pydantic schema validation due to missing fields,
            # or if the REST request timed out, return the fallback status.
            return fallback_error_response
