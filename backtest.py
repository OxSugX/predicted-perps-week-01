#!/usr/bin/env python3
"""Backtest perp strategies on Coinbase hourly spot proxy (perp marks track spot).
Cost 7bps per unit turnover. Metric: MPPM gamma=10 annualized on UTC daily returns."""
import urllib.request, json, os, math, itertools, statistics
from datetime import datetime, timezone, timedelta
SYMS=["BTC","ETH","SOL","XRP","HYPE","NEAR","UNI","ZEC"]  # venue perp list
CACHE=os.path.join(os.path.dirname(__file__),"data","hourly.json")
def fetch():
    if os.path.exists(CACHE): return json.load(open(CACHE))
    end=datetime.now(timezone.utc); start=end-timedelta(days=120)
    data={}
    for s in SYMS:
        rows=[]; cur=start
        while cur<end:
            nxt=min(cur+timedelta(hours=300),end)
            url=f"https://api.exchange.coinbase.com/products/{s}-USD/candles?granularity=3600&start={cur.isoformat()}&end={nxt.isoformat()}"
            req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
            rows+=json.load(urllib.request.urlopen(req,timeout=30))
            cur=nxt
        rows=sorted({r[0]:r for r in rows}.values())
        data[s]=[[r[0],r[4]] for r in rows]  # ts, close
        print(s,len(rows))
    json.dump(data,open(CACHE,'w')); return data
def align(data):
    common=set.intersection(*[set(t for t,_ in data[s]) for s in SYMS])
    ts=sorted(common)
    px={s:dict(data[s]) for s in SYMS}
    return ts,[[px[s][t] for s in SYMS] for t in ts]
def mppm(daily,g=10):
    if not daily: return 0
    return 365/(1-g)*math.log(sum((1+r)**(1-g) for r in daily)/len(daily))
def run(ts,px,mode,look,reb,gross,topk=2,cost=0.0007):
    w=[0.0]*len(SYMS); eq=1.0; daily={}; turn=0.0; trades=0
    for i in range(look,len(ts)-1):
        if (i-look)%reb==0:
            rets=[px[i][j]/px[i-look][j]-1 for j in range(len(SYMS))]
            vol=[]
            for j in range(len(SYMS)):
                hr=[math.log(px[k][j]/px[k-1][j]) for k in range(max(1,i-72),i)]
                vol.append(statistics.pstdev(hr)*math.sqrt(24) if len(hr)>5 else 0.03)
            score=[rets[j]/max(vol[j],0.005) for j in range(len(SYMS))]
            if mode=='mr': score=[-x for x in score]
            nw=[0.0]*len(SYMS)
            if mode in ('xs','mr'):
                order=sorted(range(len(SYMS)),key=lambda j:score[j])
                for j in order[-topk:]: nw[j]=0.5
                for j in order[:topk]: nw[j]=-0.5
            elif mode=='ts':
                for j in range(len(SYMS)): nw[j]=(1 if score[j]>0 else -1)/len(SYMS)
            elif mode=='blend':  # xs momentum + ts trend filter
                order=sorted(range(len(SYMS)),key=lambda j:score[j])
                for j in order[-topk:]: nw[j]=0.5 if score[j]>0 else 0
                for j in order[:topk]: nw[j]=-0.5 if score[j]<0 else 0
                s=sum(abs(x) for x in nw)
                if s>0: nw=[x/s for x in nw]
            # vol target: scale so expected daily vol ~ gross (gross = target vol)
            pv=math.sqrt(sum((nw[j]*vol[j])**2 for j in range(len(SYMS)))) or 1
            nw=[x*gross/pv for x in nw]
            cap=0.60  # max 60% equity notional per asset, 150% gross cap
            nw=[max(-cap,min(cap,x)) for x in nw]
            g=sum(abs(x) for x in nw)
            if g>1.5: nw=[x*1.5/g for x in nw]
            t=sum(abs(nw[j]-w[j]) for j in range(len(SYMS)))
            eq*= (1-cost*t); turn+=t; day0=datetime.fromtimestamp(ts[i],timezone.utc).date().isoformat(); daily[day0]=daily.get(day0,1.0)*(1-cost*t); trades+=sum(1 for j in range(len(SYMS)) if abs(nw[j]-w[j])>1e-9)
            w=nw
        r=sum(w[j]*(px[i+1][j]/px[i][j]-1) for j in range(len(SYMS)))
        day=datetime.fromtimestamp(ts[i+1],timezone.utc).date().isoformat()
        daily[day]=daily.get(day,1.0)*(1+r); eq*=(1+r)
    d=[v-1 for v in daily.values()]
    return dict(mppm=mppm(d),ret=eq-1,daily=d,turn=turn,trades=trades,
                worst=min(d) if d else 0,vol=statistics.pstdev(d) if len(d)>1 else 0,
                pos=sum(1 for x in d if x>0)/len(d) if d else 0)
if __name__=='__main__':
    data=fetch(); ts,px=align(data)
    print('bars',len(ts),datetime.fromtimestamp(ts[0],timezone.utc),datetime.fromtimestamp(ts[-1],timezone.utc))
    results=[]
    for mode,look,reb,gross in itertools.product(['xs','ts','mr','blend'],[6,12,24,48,72],[6,12,24],[0.003,0.005,0.008]):
        r=run(ts,px,mode,look,reb,gross)
        h=len(r['daily'])//2
        m1,m2=mppm(r['daily'][:h]),mppm(r['daily'][h:])
        results.append((min(m1,m2),r['mppm'],mode,look,reb,gross,r,m1,m2))
    results.sort(reverse=True,key=lambda x:x[0])
    for mn,mp,mode,look,reb,gross,r,m1,m2 in results[:15]:
        print(f"{mode:5} look={look:3} reb={reb:3} voltgt={gross:.3f} MPPM={mp:7.3f} half1={m1:7.3f} half2={m2:7.3f} ret={r['ret']*100:7.2f}% dvol={r['vol']*100:.3f}% worst={r['worst']*100:.3f}% pos={r['pos']*100:.0f}% turn={r['turn']:.1f} trades={r['trades']}")
    print('--- baseline naive ts24 reb24 voltgt0.005 ---')
    r=run(ts,px,'ts',24,24,0.005); print(r['mppm'],r['ret'])
    json.dump([dict(mode=m,look=l,reb=rb,gross=g,mppm=mp,m1=m1,m2=m2,ret=r['ret'],vol=r['vol'],worst=r['worst'],pos=r['pos']) for mn,mp,m,l,rb,g,r,m1,m2 in results],
              open(os.path.join(os.path.dirname(__file__),'backtest-results.json'),'w'),indent=1)
