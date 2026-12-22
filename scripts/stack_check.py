"""End-to-end API check against a chosen database: upload the sample receipt, split it, read the bill and one share.
Usage: python stack_check.py neon|sqlite   (keys come from Credential Manager; nothing is printed except results)"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, r'C:\Azure-Devops\DataGuard')
from dataguard.credstore import get_secret  # noqa: E402

target = sys.argv[1]
os.environ.update(AI_PROVIDER="gemini", GEMINI_API_KEY=get_secret("personal/gemini/api_key"), ANTHROPIC_API_KEY="",
                  DATABASE_URL=get_secret("personal/neon/evensteven_url") if target == "neon" else "",
                  DATABASE_PATH=str(Path(tempfile.mkdtemp()) / "check.db"))
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))
from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)
print("health", client.get("/api/health").json(), "| config", {k: v for k, v in client.get("/api/config").json().items() if k != "paypal_client_id"})
upload = client.post("/api/bills", files={"file": ("receipt.png", (root / "frontend/public/sample-receipt.png").read_bytes(), "image/png")})
print("upload", upload.status_code, upload.json().get("detail", ""))
bill = upload.json()
split = client.post(f"/api/bills/{bill['id']}/split", json={"people": ["Franklin", "Raj", "Mia"], "payer": "Franklin", "payee_email": "payer@example.com",
                                                           "story": ["I had the pasta, Raj got the steak, Mia and I split the dessert, everyone shared the rest."]})
print("split", split.status_code, split.json().get("detail", ""))
reread = client.get(f"/api/bills/{bill['id']}").json()
shares = reread["shares"]
print("shares", [(share["person"], share["amount"], share["status"]) for share in shares], "sum", round(sum(s["amount"] for s in shares), 2),
      "receipt total", reread["receipt"]["total"])
one = client.get(f"/api/shares/{shares[1]['id']}")
print("share page", one.status_code, one.json()["share"]["person"] if one.status_code == 200 else one.text[:200])
