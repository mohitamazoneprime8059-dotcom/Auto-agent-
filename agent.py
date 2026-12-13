import os
import time
from google import genai
from google.genai import errors

api_key = os.environ.get("GEMINI_API_KEY")
task = os.environ.get("USER_TASK", "Create a short automation plan and YouTube script")

if not api_key:
    raise RuntimeError("GEMINI_API_KEY secret missing!")

client = genai.Client(api_key=api_key)

prompt = f"""
You are an autonomous automation assistant.
User request: {task}

Respond clearly and concisely with actionable output.
"""

models_to_try = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
]

last_error = None

for model_name in models_to_try:
    for attempt in range(1, 4):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            if response and response.text:
                print(f"=== AGENT OUTPUT (model: {model_name}) ===")
                print(response.text)
                raise SystemExit(0)
        except SystemExit:
            raise
        except errors.APIError as e:
            last_error = e
            print(f"[{model_name} | try {attempt}/3] API error: {e}")
            time.sleep(3 * attempt)
        except Exception as e:
            last_error = e
            print(f"[{model_name} | try {attempt}/3] Error: {e}")
            time.sleep(3 * attempt)

raise RuntimeError(f"All models/retries failed. Last error: {last_error}")
