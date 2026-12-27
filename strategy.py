"""Steady Perp Dispersion: cross-sectional momentum, trend-filtered, vol-targeted.
MPPM(gamma=10) penalises variance ~5x and negative days heavily, so sizing targets
~0.5% daily equity vol, diversified long/short, gross cap 150%, per-asset cap 60%."""
import math, statistics
SYMS=["BTC","ETH","SOL","XRP","HYPE","NEAR","UNI","ZEC"]  # venue perp list
LOOK=12; REB_HOURS=12; VOL_TARGET=0.012; TOPK=2
def target_weights(px):
    """px: list of hourly close rows aligned to SYMS, oldest first. Returns weights."""
    i=len(px)-1
    rets=[px[i][j]/px[i-LOOK][j]-1 for j in range(len(SYMS))]
    vol=[]
    for j in range(len(SYMS)):
        hr=[math.log(px[k][j]/px[k-1][j]) for k in range(max(1,i-72),i)]
        vol.append(statistics.pstdev(hr)*math.sqrt(24) if len(hr)>5 else 0.03)
    score=[rets[j]/max(vol[j],0.005) for j in range(len(SYMS))]
    order=sorted(range(len(SYMS)),key=lambda j:score[j])
    w=[0.0]*len(SYMS)
    for j in order[-TOPK:]:
        if score[j]>0: w[j]=0.5
    for j in order[:TOPK]:
        if score[j]<0: w[j]=-0.5
    s=sum(abs(x) for x in w)
    if s==0: return w
    w=[x/s for x in w]
    pv=math.sqrt(sum((w[j]*vol[j])**2 for j in range(len(SYMS)))) or 1
    w=[max(-0.60,min(0.60,x*VOL_TARGET/pv)) for x in w]
    g=sum(abs(x) for x in w)
    if g>1.5: w=[x*1.5/g for x in w]
    return w
