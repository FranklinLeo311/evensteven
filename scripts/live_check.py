"""Check a deployed copy over HTTPS: pages, config, receipt upload, split, bill and share. Usage: python live_check.py <base url>"""
import sys
import time
from pathlib import Path

import httpx

base = sys.argv[1].rstrip("/")
root = Path(__file__).resolve().parents[1]
with httpx.Client(base_url=base, timeout=120, follow_redirects=True) as client:
    for path in ("/", "/pay/abc", "/bill/abc", "/sample-receipt.png", "/api/health", "/api/config"):
        response = client.get(path)
        print(f"GET {path} -> {response.status_code} {response.headers.get('content-type', '')[:30]}")
    print("config:", {k: v for k, v in client.get("/api/config").json().items() if k != "paypal_client_id"})
    started = time.time()
    upload = client.post("/api/bills", files={"file": ("receipt.png", (root / "frontend/public/sample-receipt.png").read_bytes(), "image/png")})
    print(f"upload -> {upload.status_code} in {time.time() - started:.1f}s", upload.json().get("detail", ""))
    bill = upload.json()
    started = time.time()
    split = client.post(f"/api/bills/{bill['id']}/split", json={"people": ["Franklin", "Raj", "Mia"], "payer": "Franklin", "payee_email": "payer@example.com",
                        "story": ["I had the pasta, Raj got the steak, Mia and I split the dessert, everyone shared the rest."]})
    print(f"split -> {split.status_code} in {time.time() - started:.1f}s", split.json().get("detail", ""))
    reread = client.get(f"/api/bills/{bill['id']}").json()
    shares = reread["shares"]
    print("shares:", [(s["person"], s["amount"], s["status"]) for s in shares], "sum", round(sum(s["amount"] for s in shares), 2), "total", reread["receipt"]["total"])
    print("share api ->", client.get(f"/api/shares/{shares[1]['id']}").status_code, "| pay page ->", client.get(f"/pay/{shares[1]['id']}").status_code)
    print("bill page:", f"{base}/bill/{bill['id']}")
