
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed"

INPUT_FILE = DATA / "gemini_batch_requests.jsonl"
JOB_FILE = DATA / "gemini_batch_job.txt"
LOCK_FILE = DATA / "gemini_batch_submission.lock"

MODEL = "gemini-2.5-flash"

# Prevent accidental duplicate submissions
if JOB_FILE.exists() or LOCK_FILE.exists():
    print("A batch has already been submitted or attempted.")
    if JOB_FILE.exists():
        print(JOB_FILE.read_text())
    raise SystemExit(0)

load_dotenv(ROOT / ".env", override=True)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Missing Gemini API key.")

client = genai.Client(api_key=api_key)

print("Uploading batch requests...")

uploaded_file = client.files.upload(
    file=str(INPUT_FILE),
    config=types.UploadFileConfig(
        display_name="movie-enrichment-4970",
        mime_type="jsonl"
    )
)

print("Uploaded file:", uploaded_file.name)

# Record submission attempt before creating the job
with LOCK_FILE.open("x") as file:
    file.write(uploaded_file.name)

print("Creating batch job...")

job = client.batches.create(
    model=MODEL,
    src=uploaded_file.name,
    config={
        "display_name": "MovieRecom-enrichment-v1"
    }
)

JOB_FILE.write_text(job.name, encoding="utf-8")

print("=" * 60)
print("BATCH SUBMITTED SUCCESSFULLY")
print("=" * 60)
print("Job name:", job.name)
print("Job state:", job.state.name)
print("Job saved to:", JOB_FILE)
