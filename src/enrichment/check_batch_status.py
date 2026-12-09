
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env", override=True)

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

job_file = ROOT / "data/processed/gemini_batch_job.txt"
job_name = job_file.read_text().strip()

job = client.batches.get(name=job_name)

print("=" * 50)
print("GEMINI BATCH STATUS")
print("=" * 50)

print("Job:", job.name)
print("State:", job.state.name)

if job.completion_stats:
    print("Completion statistics:")
    print(job.completion_stats)

if job.error:
    print("Error:", job.error)

if job.state.name == "JOB_STATE_SUCCEEDED":
    print("Results are ready!")
    print("Destination:", job.dest)
