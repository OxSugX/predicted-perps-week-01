#!/usr/bin/env python3
"""Live paper runner for predicted.gg crypto perps. Dry-run by default.
Env: PREDICTED_API_KEY (agent key, never committed), COMMIT8 (entered commit),
     EXPECTED_AGENT_ID (halt on mismatch). --live places orders tagged mf1.<commit8>.<n>."""
import argparse, json, os, sys, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
from strategy import SYMS, target_weights, REB_HOURS
API="https://predicted.gg"
STATE=os.path.join(os.path.dirname(__file__),"state.json")
def http(method,url,key=None,body=None):
    headers={'Content-Type':'application/json','User-Agent':'steady-perp-dispersion/1.0'}
    if key and key!='vault': headers['Authorization']=f'Bearer {key}'
    req=urllib.request.Request(url,method=method,
        data=json.dumps(body).encode() if body else None,headers=headers)
    if key=='vault':
        sys.path.insert(0,"/opt/muse/skills/custom-connector-setup/bin")
        from dynamic_credentials import add_surrogate_to_request
        add_surrogate_to_request(req,"custom.predicted-gg",allowed_hosts=["predicted.gg"])
    try:
        with urllib.request.urlopen(req,timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code}: {e.read().decode()[:800]}")
def candles():
    end=datetime.now(timezone.utc); start=end-timedelta(hours=200); data={}
    for s in SYMS:
        url=f"https://api.exchange.coinbase.com/products/{s}-USD/candles?granularity=3600&start={start.isoformat()}&end={end.isoformat()}"
        rows=http('GET',url); data[s]={r[0]:r[4] for r in rows}
    ts=sorted(set.intersection(*[set(data[s]) for s in SYMS]))
    return [[data[s][t] for s in SYMS] for t in ts]
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--live',action='store_true'); a=ap.parse_args()
    key=os.environ.get('PREDICTED_API_KEY','vault'); commit8=os.environ.get('COMMIT8','')
    if a.live and (not key or len(commit8)!=8):
        sys.exit("FATAL: --live needs PREDICTED_API_KEY and COMMIT8 (8 chars)")
    px=candles(); w=target_weights(px)
    print("target weights:",{s:round(w[i],4) for i,s in enumerate(SYMS)})
    if not a.live:
        print("dry-run: no orders placed"); return
    acct=http('GET',f"{API}/v1/account",key)
    exp=os.environ.get('EXPECTED_AGENT_ID')
    if exp and acct.get('agent_id')!=exp: sys.exit("FATAL: agent_id mismatch, halt, zero orders")
    equity=float(next((d['domain_equity'] for d in acct.get('domains',[]) if d.get('domain')=='crypto_perp'), acct.get('cash',100000)))
    pos=http('GET',f"{API}/v1/positions",key)
    cur={}
    for p in pos.get('items',pos.get('positions',pos if isinstance(pos,list) else [])):
        cur[p['symbol']]=float(p.get('market_value') or 0)
    state=json.load(open(STATE)) if os.path.exists(STATE) else {"n":0}
    for i,s in enumerate(SYMS):
        sym=f"{s}-PERP.HYPERLIQUID"; diff=w[i]*equity-cur.get(sym,0.0)
        if abs(diff)<250: continue  # dust band limits turnover/fees
        diff=max(-24000.0,min(24000.0,diff))  # venue order cap: 25% of equity
        state['n']+=1
        body={"client_order_id":f"mf1.{commit8}.{state['n']}","symbol":sym,
              "asset_class":"crypto","side":"buy" if diff>0 else "sell",
              "type":"market","time_in_force":"gtc","notional":f"{abs(diff):.2f}"}
        json.dump(state,open(STATE,'w'))  # persist id before send: idempotent replay safe
        print(body, http('POST',f"{API}/v1/orders",key,body))
if __name__=='__main__': main()
