"""Local check of the Gemini path: read the sample receipt, then plan a split (keys come from Credential Manager)."""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, r'C:\Azure-Devops\DataGuard')
from dataguard.credstore import get_secret  # noqa: E402

os.environ.update(AI_PROVIDER="gemini", GEMINI_API_KEY=get_secret('personal/gemini/api_key'), ANTHROPIC_API_KEY="")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import ai, splitting  # noqa: E402

started = time.time()
image = (Path(__file__).resolve().parents[1] / "frontend/public/sample-receipt.png").read_bytes()
receipt = ai.extract_receipt(image, "image/png")
print(f"read in {time.time() - started:.1f}s:", receipt.merchant, receipt.currency, f"tax {receipt.tax} tip {receipt.tip} total {receipt.total}")
for index, item in enumerate(receipt.items):
    print(f"  [{index}] {item.name} x{item.quantity:g} = {item.line_total}")
print("  warnings:", receipt.warnings)
started = time.time()
plan = ai.plan_split(receipt, ["Franklin", "Raj", "Mia"],
                     ["I had the pasta, Raj got the steak, Mia and I split the dessert, everyone shared the rest."])
print(f"split in {time.time() - started:.1f}s:", plan.summary)
for assignment in plan.assignments:
    print("  ", assignment.item_index, [(portion.person, portion.weight) for portion in assignment.portions])
print("  questions:", plan.questions)
print("  notes:", [(note.person, note.note) for note in plan.notes])
