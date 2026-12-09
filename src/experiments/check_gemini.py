
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env", override=True)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise RuntimeError("GEMINI_API_KEY is missing from .env")

client = genai.Client(api_key=api_key)

print("API key loaded successfully.")
print("\nAvailable Gemini Flash models:\n")

for model in client.models.list():
    if "flash" in model.name.lower():
        print(model.name)

print("\nConnection successful.")
