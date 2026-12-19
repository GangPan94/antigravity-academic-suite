#!/usr/bin/env python3
import os
import sys
import json
import urllib.request
import urllib.error

def map_model_name(model_name: str) -> str:
    raw = model_name.strip().lower()
    # Strip parentheticals like "(High)" or "(Medium)" after checking full string
    name = raw.split('(')[0].strip()

    # Map to standard public Gemini API model IDs (check Helium/Hydrogen/Flash before generic gemini-4/pro)
    if "helium" in raw or "hydrogen" in raw or "flash" in raw:
        return "gemini-2.5-flash"
    elif "carbon" in raw or "argon" in raw or "neon" in raw or "orchestrator" in raw or "pro" in raw or "gemini-4" in raw or "gemini-3" in raw:
        return "gemini-2.5-pro"
    return name

def call_gemini(prompt: str, model_name: str = "gemini-2.5-pro", effort: str = "high") -> str:
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        print("[Error] Gemini API key not found. Please set GEMINI_API_KEY or GOOGLE_API_KEY.", file=sys.stderr)
        sys.exit(1)

    mapped_model = map_model_name(model_name)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{mapped_model}:generateContent?key={api_key}"

    # Map effort levels to thinkingBudget (in tokens)
    # gemini-2.5-pro uses thinkingConfig for reasoning
    # Enforce >= medium floor for Helium / Hydrogen / Flash tier
    effort_lower = effort.lower()
    if ("helium" in model_name.lower() or "hydrogen" in model_name.lower() or "flash" in mapped_model.lower()) and effort_lower in ("low", "minimal"):
        effort_lower = "medium"

    thinking_budget = 0
    if effort_lower == "low":
        thinking_budget = 1024
    elif effort_lower == "medium":
        thinking_budget = 4096
    elif effort_lower in ("high", "max", "xhigh"):
        thinking_budget = 16384

    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": prompt
                    }
                ]
            }
        ]
    }

    # Add thinkingConfig inside generationConfig if thinking_budget > 0
    if thinking_budget > 0:
        payload["generationConfig"] = {
            "thinkingConfig": {
                "thinkingBudget": thinking_budget
            }
        }

    headers = {
        "Content-Type": "application/json"
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            
            # Parse candidate text from Gemini response structure
            try:
                candidates = res_data.get("candidates", [])
                if not candidates:
                    return f"Error: No candidates returned in response. Response: {res_data}"
                
                parts = candidates[0].get("content", {}).get("parts", [])
                if not parts:
                    return f"Error: No parts found in candidates. Response: {res_data}"
                
                return parts[0].get("text", "")
            except Exception as e:
                return f"Error parsing response: {e}. Raw response: {res_data}"

    except urllib.error.HTTPError as e:
        error_msg = e.read().decode("utf-8")
        print(f"[Error] Gemini API HTTP Error: {e.code} - {e.reason}\nResponse: {error_msg}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"[Error] Gemini API Request Failed: {e}", file=sys.stderr)
        sys.exit(1)
