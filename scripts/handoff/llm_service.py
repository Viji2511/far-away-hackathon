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

    @classmethod
    def generate_emergency_template(
        cls,
        service_name: str,
        incident_dict: Dict[str, Any],
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: int = 30
    ) -> str:
        """Generates a filled emergency handoff template using the LLM provider, with local fallback."""
        from datetime import datetime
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
                print(f"[LLMService] Warning: Failed to read .env file: {env_err}")

        model = model or os.environ.get("LLM_MODEL")
        api_key = api_key or os.environ.get("LLM_API_KEY")

        # Try raw HTTP call to LLM
        if model and api_key and model.lower() != "mock":
            try:
                # System Prompt instructing the LLM to fill in the template
                templates = {
                    "MEDICAL TEAM": "Medical Assistance Request Template",
                    "POLICE": "Police Assistance Request Template",
                    "HAZMAT": "Hazmat Assistance Request Template",
                    "FIRE SUPPORT": "Fire Support Request Template"
                }
                selected_name = templates.get(service_name, "Medical Assistance Request Template")
                
                system_prompt = (
                    f"You are an EMERGENCY DISPATCH ASSISTANT. Your job is to fill in the emergency request template for {selected_name} "
                    "using the provided real-world incident details. Generate logically sound estimates/descriptions for the template fields "
                    "based on the incident type, severity, and location.\n\n"
                    "Strict rules:\n"
                    "- Return ONLY the completed template text with all fields filled in.\n"
                    "- Do not include markdown code block wraps (like ```) or extra conversational explanation.\n"
                    "- Ensure the filled fields make sense for the emergency type.\n"
                )

                templates_content = {
                    "MEDICAL TEAM": """Medical Assistance Request
Incident ID: [ID]
Date/Time: [Timestamp]
Location: [Coords]
Incident Type: [Type]
Priority: [Severity]
Patient Situation
Total injured: [Estimate]
Trapped persons: [Estimate]
Conscious/unconscious: [Estimate]
Visible major injuries: [Estimate]
Patients requiring immediate evacuation: [Estimate]
Scene Conditions
Fire status: [Estimate]
Smoke/toxic exposure: [Yes / No]
Chemical hazard: [Yes / No]
Structural risk: [Yes / No]
Road/access status: [Open / Blocked]
Current Action
First aid provided: [Yes / No]
Evacuation started: [Yes / No]
Patients awaiting medical assistance: [Number]
Unresolved Issue
[Formulate a concise sentence explaining the unresolved rescue/medical situation]
Requested Action
[Formulate a call to action for EMS/ambulance support]""",
                    "POLICE": """Police Assistance Request
Incident ID: [ID]
Date/Time: [Timestamp]
Location: [Coords]
Incident Type: [Type]
Priority: [Severity]
Security Situation
Crowd size/behavior: [Estimate]
Threat level: [Estimate]
Trapped/hostile persons: [Estimate]
Perimeter secured: [Yes / No]
Evacuation route status: [Estimate]
Scene Conditions
Fire status: [Estimate]
Traffic congestion: [Yes / No]
Access barriers: [Yes / No]
Hazardous zones: [Yes / No]
Road/access status: [Open / Blocked]
Current Action
Crowd control initiated: [Yes / No]
Road blockades set up: [Yes / No]
Areas needing immediate security: [Specific areas]
Unresolved Issue
[Formulate a concise sentence explaining the current crowd or security issue blocking fire operations]
Requested Action
[Formulate a request for crowd control and perimeter security]""",
                    "HAZMAT": """Hazmat Assistance Request
Incident ID: [ID]
Date/Time: [Timestamp]
Location: [Coords]
Incident Type: [Type]
Priority: [Severity]
Hazard Situation
Chemical/material type: [Estimate]
Leak status: [Active / Contained / Unknown]
Spill volume: [Estimate]
Toxic vapor threat: [Yes / No]
Waterway contamination: [Yes / No]
Scene Conditions
Fire status: [Estimate]
Explosion risk: [Yes / No]
Corrosive threat: [Yes / No]
Reactive threat: [Yes / No]
Road/access status: [Open / Blocked]
Current Action
Containment initiated: [Yes / No]
Evacuation radius established: [Yes / No]
Unresolved Issue
[Formulate a concise sentence explaining the hazardous chemical leak or contamination issue]
Requested Action
[Formulate a call to action for the Hazmat response team]""",
                    "FIRE SUPPORT": """Fire Support Request
Incident ID: [ID]
Date/Time: [Timestamp]
Location: [Coords]
Incident Type: [Type]
Priority: [Severity]
Fire Situation
Fire spread rate: [High / Medium / Low]
Structure type affected: [Estimate]
Water pressure/sources: [Estimate]
Backdraft risk: [Yes / No]
Flashover risk: [Yes / No]
Scene Conditions
Smoke density: [Heavy / Medium / Light]
Wind speed/direction: [Estimate]
Adjoining structures threatened: [Yes / No]
Power lines down: [Yes / No]
Road/access status: [Open / Blocked]
Current Action
Attack strategy: [Estimate]
Auxiliary water supply connected: [Yes / No]
Unresolved Issue
[Formulate a concise sentence explaining why backup fire suppression support is required]
Requested Action
[Formulate a call to action for auxiliary water tenders or specialized fire support]"""
                }

                selected_template = templates_content.get(service_name, templates_content["MEDICAL TEAM"])
                
                user_prompt = (
                    f"Here is the incident data:\n{json.dumps(incident_dict, indent=2)}\n\n"
                    f"Please fill out this exact template:\n\n{selected_template}"
                )

                if "gemini" in model.lower():
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
                    headers = {"Content-Type": "application/json"}
                    payload = {
                        "contents": [
                            {
                                "parts": [
                                    {"text": f"{system_prompt}\n\n{user_prompt}"}
                                ]
                            }
                        ],
                        "generationConfig": {
                            "temperature": 0.2
                        }
                    }
                    res = requests.post(url, headers=headers, json=payload, timeout=timeout)
                    if res.status_code == 200:
                        text = res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                        text = re.sub(r"^```[a-zA-Z]*\n", "", text)
                        text = re.sub(r"\n```$", "", text)
                        return text
                    else:
                        print(f"[LLMService] Gemini template API returned error status {res.status_code}: {res.text}")

                elif "gpt" in model.lower() or "o1" in model.lower() or "openai" in model.lower():
                    url = "https://api.openai.com/v1/chat/completions"
                    headers = {
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    }
                    payload = {
                        "model": model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        "temperature": 0.2
                    }
                    res = requests.post(url, headers=headers, json=payload, timeout=timeout)
                    if res.status_code == 200:
                        return res.json()["choices"][0]["message"]["content"].strip()
                    else:
                        print(f"[LLMService] OpenAI template API returned error status {res.status_code}: {res.text}")

            except Exception as api_err:
                print(f"[LLMService] Warning: API template generation failed, using rule fallback: {api_err}")

        # Local rule-based fallback generator
        time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        inc_id = incident_dict.get("incident_id", "INC0001")
        inc_type = str(incident_dict.get("type") or incident_dict.get("incident_type") or "Fire")
        sev = incident_dict.get("severity", 3)
        lat = incident_dict.get("lat", incident_dict.get("latitude", 13.04))
        lon = incident_dict.get("lon", incident_dict.get("longitude", 80.24))

        sev_map = {4: "CRITICAL", 3: "HIGH", 2: "MEDIUM", 1: "LOW"}
        priority = sev_map.get(sev, "HIGH")

        if service_name == "POLICE":
            crowd_size = "Large / agitated (100+ people)" if sev >= 3 else "Moderate / curious (30-50 people)"
            threat_level = "High" if sev >= 3 else "Medium"
            traffic = "Yes" if sev >= 2 else "No"
            return f"""Police Assistance Request
Incident ID: {inc_id}
Date/Time: {time_str}
Location: Lat {lat:.4f}, Lon {lon:.4f} (Chennai Metro Zone)
Incident Type: {inc_type}
Priority: {priority}
Security Situation
Crowd size/behavior: {crowd_size}
Threat level: {threat_level}
Trapped/hostile persons: None reported
Perimeter secured: No
Evacuation route status: Obstructed by onlookers
Scene Conditions
Fire status: Active - Suppression in progress
Traffic congestion: {traffic}
Access barriers: Yes
Hazardous zones: Yes
Road/access status: Blocked
Current Action
Crowd control initiated: No
Road blockades set up: No
Areas needing immediate security: Fire tender access lane and active hot zone perimeter
Unresolved Issue
Crowds and traffic congestion block rapid entry for backup fire tenders on the main road.
Requested Action
Dispatch Police units for crowd control, perimeter security, and traffic management immediately."""

        elif service_name == "HAZMAT":
            material = "Industrial chemical / solvent" if "Industrial" in inc_type or "Hazmat" in inc_type else "Toxic plastic smoke residues"
            leak = "Active" if sev >= 3 else "Contained"
            volume = "Approx 500 liters" if sev >= 3 else "Approx 50 liters"
            toxic_vap = "Yes" if sev >= 3 else "No"
            explosion = "Yes" if sev >= 3 else "No"
            return f"""Hazmat Assistance Request
Incident ID: {inc_id}
Date/Time: {time_str}
Location: Lat {lat:.4f}, Lon {lon:.4f} (Industrial Zone Sector)
Incident Type: {inc_type}
Priority: {priority}
Hazard Situation
Chemical/material type: {material}
Leak status: {leak}
Spill volume: {volume}
Toxic vapor threat: {toxic_vap}
Waterway contamination: Yes
Scene Conditions
Fire status: Active - High temperature fire
Explosion risk: {explosion}
Corrosive threat: Yes
Reactive threat: No
Road/access status: Blocked
Current Action
Containment initiated: Yes (Sandbagging underway)
Evacuation radius established: Yes (100m zone)
Unresolved Issue
Active spill threatens nearby storm water drains; chemical signature is unidentified.
Requested Action
Dispatch Hazmat containment team for chemical identification, neutralization, and isolation support."""

        elif service_name == "FIRE SUPPORT":
            spread = "High" if sev >= 3 else "Medium"
            structure = "Commercial/Industrial building" if "Industrial" in inc_type else "Residential apartment block"
            water = "Insufficient (nearest hydrant defective)" if sev >= 3 else "Available"
            smoke = "Heavy" if sev >= 3 else "Medium"
            threatened = "Yes" if sev >= 3 else "No"
            return f"""Fire Support Request
Incident ID: {inc_id}
Date/Time: {time_str}
Location: Lat {lat:.4f}, Lon {lon:.4f} (Chennai Central)
Incident Type: {inc_type}
Priority: {priority}
Fire Situation
Fire spread rate: {spread}
Structure type affected: {structure}
Water pressure/sources: {water}
Backdraft risk: Yes
Flashover risk: Yes
Scene Conditions
Smoke density: {smoke}
Wind speed/direction: 18 km/h North-East
Adjoining structures threatened: {threatened}
Power lines down: Yes
Road/access status: Blocked
Current Action
Attack strategy: Defensive (protecting exposures)
Auxiliary water supply connected: No
Unresolved Issue
Rapid fire spread with insufficient local hydrants; adjoining structures containing wood and paint are threatened.
Requested Action
Dispatch auxiliary fire support units and high-capacity water tenders for containment backup."""

        else: # MEDICAL TEAM
            injured = "5-8 persons" if sev >= 3 else "1-2 persons"
            trapped = "3 persons" if sev >= 3 else "None"
            conscious = "Unconscious (smoke inhalation)" if sev >= 3 else "Conscious"
            evac = "4 persons" if sev >= 3 else "1 person"
            smoke_exp = "Yes" if sev >= 2 else "No"
            first_aid = "Yes" if sev >= 2 else "No"
            awaiting = "3 awaiting triage" if sev >= 3 else "1 awaiting assessment"
            return f"""Medical Assistance Request
Incident ID: {inc_id}
Date/Time: {time_str}
Location: Lat {lat:.4f}, Lon {lon:.4f} (Chennai Metro)
Incident Type: {inc_type}
Priority: {priority}
Patient Situation
Total injured: {injured}
Trapped persons: {trapped}
Conscious/unconscious: {conscious}
Visible major injuries: Thermal burns and severe smoke inhalation
Patients requiring immediate evacuation: {evac}
Scene Conditions
Fire status: Active
Smoke/toxic exposure: {smoke_exp}
Chemical hazard: No
Structural risk: Yes
Road/access status: Blocked
Current Action
First aid provided: {first_aid}
Evacuation started: Yes
Patients awaiting medical assistance: {awaiting}
Unresolved Issue
Multiple victims suffer from respiratory distress due to dense smoke; active containment limits immediate ambulance entry.
Requested Action
Dispatch EMS/ambulance support for casualty assessment, treatment and evacuation."""

    @classmethod
    def generate_conclusion_note(
        cls,
        incident_dict: Dict[str, Any],
        user_inputs: Dict[str, Any],
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: int = 30
    ) -> str:
        """Generates a professional incident conclusion/closure report using LLM or local fallback."""
        from datetime import datetime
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
                print(f"[LLMService] Warning: Failed to read .env file: {env_err}")

        model = model or os.environ.get("LLM_MODEL")
        api_key = api_key or os.environ.get("LLM_API_KEY")

        # Extract values
        inc_id = incident_dict.get("incident_id", "INC_UNKNOWN")
        inc_type = str(incident_dict.get("type") or "Structure Fire")
        lat = incident_dict.get("lat", 13.04)
        lon = incident_dict.get("lon", 80.24)
        units = ", ".join(incident_dict.get("recommended_units") or ["APP01"])
        rt = incident_dict.get("predicted_rt", "12.0")
        
        water = user_inputs.get("water_used", "0")
        casualties = user_inputs.get("casualties", "0")
        cause = user_inputs.get("cause", "Under Investigation")
        damage = user_inputs.get("damage", "Unknown")
        remarks = user_inputs.get("remarks", "Operations completed successfully.")

        system_prompt = (
            "You are a Senior Fire Command Officer writing an official Incident Closure & Conclusion Report. "
            "Combine the automatically recorded dispatch parameters with the manual scene inputs to generate "
            "a highly professional, structured conclusion note for the Tamil Nadu Fire & Rescue Services archive.\n\n"
            "Format of report:\n"
            "--- INCIDENT CONCLUSION REPORT ---\n"
            "Incident ID:\n"
            "Type & Location:\n"
            "Dispatch Summary:\n"
            "Scene Metrics:\n"
            "- Water/foam volume expended:\n"
            "- Confirmed casualties:\n"
            "- Estimated damage:\n"
            "Final Investigation Findings:\n"
            "- Probable Cause:\n"
            "Chronological Summary of Operations:\n"
            "[Write a professional 2-3 sentence paragraph explaining how units arrived, combated the fire, and completed overhaul operations.]\n"
            "Officer Remarks:\n"
            "[Write a short summary statement]\n\n"
            "Strict rules:\n"
            "- Return ONLY the completed report text. Do not include markdown blocks or introductory text."
        )

        user_prompt = (
            f"Dispatch Data:\n"
            f"- Incident ID: {inc_id}\n"
            f"- Incident Type: {inc_type}\n"
            f"- Coordinates: Lat {lat:.4f}, Lon {lon:.4f}\n"
            f"- Dispatched Units: {units}\n"
            f"- Response Time: {rt} min\n\n"
            f"Firefighter Scene Inputs:\n"
            f"- Water/Foam Used: {water} Liters\n"
            f"- Casualties: {casualties}\n"
            f"- Cause: {cause}\n"
            f"- Property Damage: {damage}\n"
            f"- Crew Remarks: {remarks}"
        )

        if model and api_key and model.lower() != "mock":
            try:
                if "gemini" in model.lower():
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
                    headers = {"Content-Type": "application/json"}
                    payload = {
                        "contents": [
                            {
                                "parts": [
                                    {"text": f"{system_prompt}\n\n{user_prompt}"}
                                ]
                            }
                        ],
                        "generationConfig": {
                            "temperature": 0.2
                        }
                    }
                    res = requests.post(url, headers=headers, json=payload, timeout=timeout)
                    if res.status_code == 200:
                        text = res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                        text = re.sub(r"^```[a-zA-Z]*\n", "", text)
                        text = re.sub(r"\n```$", "", text)
                        return text
                elif "gpt" in model.lower() or "o1" in model.lower() or "openai" in model.lower():
                    url = "https://api.openai.com/v1/chat/completions"
                    headers = {
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    }
                    payload = {
                        "model": model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        "temperature": 0.2
                    }
                    res = requests.post(url, headers=headers, json=payload, timeout=timeout)
                    if res.status_code == 200:
                        return res.json()["choices"][0]["message"]["content"].strip()
            except Exception as api_err:
                print(f"[LLMService] Warning: API conclusion note generation failed, using rule fallback: {api_err}")

        # Local rule-based fallback generator
        time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"""--- INCIDENT CONCLUSION REPORT ---
Incident ID: {inc_id}
Date/Time: {time_str}
Type & Location: {inc_type} at Lat {lat:.4f}, Lon {lon:.4f}
Dispatch Summary: Mobilized units {units} with an estimated response time of {rt} minutes.

Scene Metrics:
- Water/foam volume expended: {water} Liters
- Confirmed casualties: {casualties}
- Estimated damage: {damage}

Final Investigation Findings:
- Probable Cause: {cause}

Chronological Summary of Operations:
Upon dispatch, TNFRS units {units} proceeded en route and arrived on-scene within {rt} minutes. Crews established a defensive perimeter and connected high-capacity tenders to contain the {inc_type.lower()}. Attack strategy succeeded in isolating the active flame zones. Overhaul and cooling operations were completed.

Officer Remarks:
{remarks}"""

    @classmethod
    def generate_followup_note(
        cls,
        incident_dict: Dict[str, Any],
        user_inputs: Dict[str, Any],
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: int = 30
    ) -> str:
        """Generates a professional incident follow-up and shift handoff note using LLM or local fallback."""
        from datetime import datetime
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
                print(f"[LLMService] Warning: Failed to read .env file: {env_err}")

        model = model or os.environ.get("LLM_MODEL")
        api_key = api_key or os.environ.get("LLM_API_KEY")

        # Extract values
        inc_id = incident_dict.get("incident_id", "INC_UNKNOWN")
        inc_type = incident_dict.get("type", "Structure Fire")
        lat = incident_dict.get("lat", 13.04)
        lon = incident_dict.get("lon", 80.24)
        units = ", ".join(incident_dict.get("recommended_units") or ["APP01"])
        
        progress = user_inputs.get("progress", "Under Containment")
        next_actions = user_inputs.get("next_actions", "Monitor scene.")
        scheduled_date = user_inputs.get("scheduled_date", "Tomorrow")
        remarks = user_inputs.get("remarks", "Handoff required.")

        system_prompt = (
            "You are a Senior Fire Command Officer writing an official Shift Handoff & Follow-Up Note. "
            "Write a highly professional, structured report for the incoming shift crew, detailing what work has been completed, "
            "what progress is made, and what specific tasks are scheduled for tomorrow.\n\n"
            "Format of report:\n"
            "=== SHIFT HANDOFF & FOLLOW-UP NOTE ===\n"
            "Incident ID:\n"
            "Current State: [State description]\n"
            "Handoff Schedule Date: [Scheduled date]\n"
            "Summary of Completed Actions:\n"
            "[Brief professional summary of what units achieved today]\n"
            "Pending Issues & Open Risks:\n"
            "[List of remaining tasks and hazards]\n"
            "Scheduled Tasks for Tomorrow:\n"
            "[List of actions for tomorrow's shift crew]\n"
            "Command Remarks:\n"
            "[Officer remarks]\n\n"
            "Strict rules:\n"
            "- Return ONLY the completed report text. Do not include markdown blocks or conversational text."
        )

        user_prompt = (
            f"Incident Data:\n"
            f"- Incident ID: {inc_id}\n"
            f"- Type: {inc_type}\n"
            f"- Location: Lat {lat:.4f}, Lon {lon:.4f}\n"
            f"- Assigned Units: {units}\n\n"
            f"Shift Progress Inputs:\n"
            f"- Current Progress: {progress}\n"
            f"- Next Shift Actions: {next_actions}\n"
            f"- Scheduled Action Date: {scheduled_date}\n"
            f"- Shift Remarks: {remarks}"
        )

        if model and api_key and model.lower() != "mock":
            try:
                if "gemini" in model.lower():
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
                    headers = {"Content-Type": "application/json"}
                    payload = {
                        "contents": [
                            {
                                "parts": [
                                    {"text": f"{system_prompt}\n\n{user_prompt}"}
                                ]
                            }
                        ],
                        "generationConfig": {
                            "temperature": 0.2
                        }
                    }
                    res = requests.post(url, headers=headers, json=payload, timeout=timeout)
                    if res.status_code == 200:
                        text = res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                        text = re.sub(r"^```[a-zA-Z]*\n", "", text)
                        text = re.sub(r"\n```$", "", text)
                        return text
                elif "gpt" in model.lower() or "o1" in model.lower() or "openai" in model.lower():
                    url = "https://api.openai.com/v1/chat/completions"
                    headers = {
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    }
                    payload = {
                        "model": model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        "temperature": 0.2
                    }
                    res = requests.post(url, headers=headers, json=payload, timeout=timeout)
                    if res.status_code == 200:
                        return res.json()["choices"][0]["message"]["content"].strip()
            except Exception as api_err:
                print(f"[LLMService] Warning: API follow-up note generation failed, using rule fallback: {api_err}")

        # Local rule-based fallback generator
        time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"""=== SHIFT HANDOFF & FOLLOW-UP NOTE ===
Incident ID: {inc_id}
Date/Time: {time_str}
Current State: {progress} - Handoff Scheduled for {scheduled_date}

Summary of Completed Actions:
Today, responding units {units} completed main suppression operations at Lat {lat:.4f}, Lon {lon:.4f}. Active large-scale combustion has been knocked down. Scene perimeter is established.

Pending Issues & Open Risks:
- Smoldering hotspots remaining in internal structure cavities.
- Structural integrity concerns in secondary floors.
- Hazardous dust containment active.

Scheduled Tasks for Tomorrow ({scheduled_date}):
1. Re-inspect scene for thermal hotspot reactivation.
2. Conduct final overhaul and safety certification.
3. {next_actions}

Command Remarks:
{remarks}"""

    @classmethod
    def generate_dept_handoff_note(
        cls,
        incident_dict: Dict[str, Any],
        user_inputs: Dict[str, Any],
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: int = 30
    ) -> str:
        """Generates a professional department-to-department handoff note using LLM or local fallback."""
        from datetime import datetime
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
                print(f"[LLMService] Warning: Failed to read .env file: {env_err}")

        model = model or os.environ.get("LLM_MODEL")
        api_key = api_key or os.environ.get("LLM_API_KEY")

        # Extract values
        inc_id = incident_dict.get("incident_id", "INC_UNKNOWN")
        inc_type = incident_dict.get("type", "Structure Fire")
        lat = incident_dict.get("lat", 13.04)
        lon = incident_dict.get("lon", 80.24)
        units = ", ".join(incident_dict.get("recommended_units") or ["APP01"])
        
        target_dept = user_inputs.get("target_dept", "POLICE")
        reason = user_inputs.get("reason", "Perimeter security.")
        remarks = user_inputs.get("remarks", "Fire operations completed.")

        system_prompt = (
            "You are a Senior Fire Command Officer writing an official INTER-DEPARTMENTAL TRANSFER & HANDOFF REPORT. "
            "Write a highly professional, formal memo handing over control of the incident scene from the Tamil Nadu "
            "Fire & Rescue Services (TNFRS) to another public administration department (e.g. Police, Medical, Civil authorities) "
            "now that primary firefighting operations have successfully concluded.\n\n"
            "Format of report:\n"
            "=== TNFRS INTER-DEPARTMENTAL SCENE HANDOFF ===\n"
            "Incident ID:\n"
            "Lead Fire Suppression Crew: [Crew name/units]\n"
            "Receiving Agency: [Agency name]\n"
            "Transfer Date & Time: [Timestamp]\n"
            "Completed Fire Containment Status:\n"
            "[Brief professional summary confirming fire is fully extinguished/controlled by TNFRS]\n"
            "Handoff Reason & Required Secondary Operations:\n"
            "[List of tasks required from the receiving agency, e.g. security patrol, casualty triage, pollution control]\n"
            "Special Directives / Safety Hazards Handed Over:\n"
            "[Safety instructions regarding structural collapse, toxic ash, traffic barriers]\n"
            "Authorized Crew Sign-off:\n"
            "[Command remarks]\n\n"
            "Strict rules:\n"
            "- Return ONLY the completed report text. Do not include markdown blocks or conversational text."
        )

        user_prompt = (
            f"Incident Data:\n"
            f"- Incident ID: {inc_id}\n"
            f"- Type: {inc_type}\n"
            f"- Location: Lat {lat:.4f}, Lon {lon:.4f}\n"
            f"- Responding Crews: {units}\n\n"
            f"Department Handoff Inputs:\n"
            f"- Receiving Department: {target_dept}\n"
            f"- Secondary Tasks Needed: {reason}\n"
            f"- Command Handoff Remarks: {remarks}"
        )

        if model and api_key and model.lower() != "mock":
            try:
                if "gemini" in model.lower():
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
                    headers = {"Content-Type": "application/json"}
                    payload = {
                        "contents": [
                            {
                                "parts": [
                                    {"text": f"{system_prompt}\n\n{user_prompt}"}
                                ]
                            }
                        ],
                        "generationConfig": {
                            "temperature": 0.2
                        }
                    }
                    res = requests.post(url, headers=headers, json=payload, timeout=timeout)
                    if res.status_code == 200:
                        text = res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                        text = re.sub(r"^```[a-zA-Z]*\n", "", text)
                        text = re.sub(r"\n```$", "", text)
                        return text
                elif "gpt" in model.lower() or "o1" in model.lower() or "openai" in model.lower():
                    url = "https://api.openai.com/v1/chat/completions"
                    headers = {
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    }
                    payload = {
                        "model": model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        "temperature": 0.2
                    }
                    res = requests.post(url, headers=headers, json=payload, timeout=timeout)
                    if res.status_code == 200:
                        return res.json()["choices"][0]["message"]["content"].strip()
            except Exception as api_err:
                print(f"[LLMService] Warning: API handoff note generation failed, using rule fallback: {api_err}")

        # Local rule-based fallback generator
        time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"""=== TNFRS INTER-DEPARTMENTAL SCENE HANDOFF ===
Incident ID: {inc_id}
Lead Fire Suppression Crew: TNFRS Chennai {units}
Receiving Agency: {target_dept}
Transfer Date & Time: {time_str}

Completed Fire Containment Status:
The active {inc_type.lower()} has been successfully contained and fully knocked down. Overhaul and hotspot cooling have been executed by TNFRS Crews. Thermal signature scans indicate no active combustion.

Handoff Reason & Required Secondary Operations:
{reason}

Special Directives / Safety Hazards Handed Over:
Please secure the perimeter and regulate traffic flow. Structural stability has not been certified; personnel should not enter building structures without safety gear.

Authorized Crew Sign-off:
{remarks}"""
