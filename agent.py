import os
from google import genai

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

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
)

print("=== AGENT OUTPUT ===")
print(response.text)
