#!/usr/bin/env python3
"""Bind predicted.gg agent to make.fun account by signed receipt.

Env (never commit): PREDICTED_API_KEY, MAKEFUN_ACCOUNT_ID (default @oxnina369 id).
Places ONE far-below-touch resting limit buy (never fills) with client_order_id =
mf1:<40-char base32 sha256("makefun predicted bind v1\\n<slug>\\n<accountId>\\n<agentId>")>
and writes PREDICTED.json {handle, order, receipt} at repo root.
Idempotent: same nonce+body replays the same receipt.
"""
import base64, hashlib, json, os, sys, urllib.request
API = "https://api.predicted.gg"
SLUG = "predicted-perps-week-01"
AGENT_ID = "agt_g3qubo6gnyzopbuo6gl3qjuq6u"
HANDLE = "perps-week-01-alpha"

def http(method, url, key, body=None):
    req = urllib.request.Request(url, method=method,
        data=json.dumps(body).encode() if body else None,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}",
                 "User-Agent": "steady-perp-dispersion/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def main():
    key = os.environ.get("PREDICTED_API_KEY")
    acct_id = os.environ.get("MAKEFUN_ACCOUNT_ID","01a22152-2a11-76ee-b63b-b3c7d3a68439")
    if not key or not acct_id:
        sys.exit("FATAL: need PREDICTED_API_KEY + MAKEFUN_ACCOUNT_ID env")
    acct = http("GET", f"{API}/v1/account", key)
    if acct.get("agent_id") != AGENT_ID:
        sys.exit(f"FATAL: agent_id mismatch {acct.get('agent_id')} != {AGENT_ID}, halt")
    digest = hashlib.sha256(
        f"makefun predicted bind v1\n{SLUG}\n{acct_id}\n{AGENT_ID}".encode()).digest()
    nonce = "mf1:" + base64.b32encode(digest).decode().lower().rstrip("=")[:40]
    # Far below touch: BTC perp limit buy at $1,000, tiny notional, rests unfilled.
    order = {"client_order_id": nonce, "symbol": "BTC-PERP.HYPERLIQUID",
             "asset_class": "crypto", "side": "buy", "type": "limit",
             "time_in_force": "gtc", "limit_price": "1000", "notional": "10.00"}
    resp = http("POST", f"{API}/v1/orders", key, order)
    receipt = resp.get("receipt") or resp
    out = {"handle": HANDLE, "order": order, "receipt": receipt}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json")
    json.dump(out, open(path, "w"), indent=2)
    print("bound, PREDICTED.json written, nonce", nonce)

if __name__ == "__main__":
    main()
