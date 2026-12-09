
import os
import json
from pathlib import Path

from dotenv import load_dotenv
from google import genai

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed"

load_dotenv(ROOT / ".env", override=True)

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

job_name = (
    DATA / "gemini_batch_job.txt"
).read_text().strip()

job = client.batches.get(name=job_name)

if job.state.name != "JOB_STATE_SUCCEEDED":
    raise RuntimeError(f"Batch state: {job.state.name}")

if not job.dest or not job.dest.file_name:
    raise RuntimeError("Result file not available.")

output = DATA / "gemini_batch_results.jsonl"

print("Downloading Gemini results...")

content = client.files.download(
    file=job.dest.file_name
)

if not content:
    raise RuntimeError("Downloaded file is empty.")

temporary = output.with_suffix(".tmp")
temporary.write_bytes(content)
temporary.replace(output)

total = 0
successful = 0
failed = 0

with output.open(encoding="utf-8") as file:
    for line in file:
        if not line.strip():
            continue

        total += 1
        record = json.loads(line)

        if record.get("response") and not record.get("error"):
            successful += 1
        else:
            failed += 1

print("=" * 50)
print("BATCH DOWNLOAD COMPLETE")
print("=" * 50)

print(f"Expected responses: 4970")
print(f"Received responses: {total}")
print(f"Responses without explicit errors: {successful}")
print(f"Failed responses: {failed}")
print(f"File size: {output.stat().st_size / 1024**2:.2f} MB")
print(f"Saved to: {output}")
