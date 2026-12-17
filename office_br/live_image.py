"""B&R evidence-only image. Never paint invented price levels."""
from __future__ import annotations
import json
import math
import os
import tempfile
from datetime import datetime, timezone

def render(row, bars):
    if not isinstance(bars,list) or len(bars)<100:
        raise ValueError("missing Binance Futures M15 history")
    prices=[(float(x["open"]),float(x["high"]),float(x["low"]),float(x["close"])) for x in bars]
    if not all(all(math.isfinite(p) and p>0 for p in b) for b in prices):
        raise ValueError("invalid candles")
    last=datetime.fromisoformat(str(bars[-1]["ts"]).replace("Z","+00:00")).timestamp()
    try: _tf=float(json.loads(row["hyp_json"]).get("tf_s",900)) if isinstance(row.get("hyp_json"),str) else 900.0
    except Exception: _tf=900.0
    if float(row["confirm_ts"])-last>_tf or last>float(row["confirm_ts"]):
        raise ValueError("candles not aligned with signal confirmation")
    if str(row.get("sig_id","")).startswith(("TD|","SW|","BN|","IM|","RP|","TR|","PR|","DP|","CV|")):
        from office_br.td_image import render_td
        return render_td(row,bars)
    from matplotlib import pyplot as plt
    from matplotlib.patches import Rectangle
    from office_price_format import format_px
    sym=row["symbol"]
    target=json.loads(row["targets_json"]) if isinstance(row["targets_json"],str) else row["targets_json"]
    td=str(row.get("sig_id","")).startswith("TD|")
    vals=[("План H1" if td else "Пробій",float(row["level"]),"#62b7fd"),("Вхід",float(row["entry"]),"#facb45"),("SL",float(row["sl"]),"#fb465a")]
    vals.extend((f"TP{i}",float(z["p"]),"#32db86") for i,z in enumerate(target[:3],1))
    fig,ax=plt.subplots(figsize=(8.2,9.4),facecolor="#071521")
    fig.subplots_adjust(left=.09,right=.88,bottom=.07,top=.87)
    fig.text(.07,.958,(f"TD-{row['seq']} · ТЕСТ" if td else f"B&R-{row['seq']}"),color="#b9c6d6",fontsize=12,fontweight="bold")
    fig.text(.07,.907,sym+"  ·  "+row["direction"],color="#f4434b" if row["direction"]=="SHORT" else "#119f6a",fontsize=21,fontweight="bold")
    ax.set_facecolor("#071521")
    sample=prices[-95:]
    for i,(o,h,l,c) in enumerate(sample):
        clr="#00c9a6" if c>=o else "#fb4f60"
        ax.vlines(i,l,h,color=clr,linewidth=0.8)
        ax.add_patch(Rectangle((i-.32,min(o,c)),.64,max(abs(c-o),1e-12),facecolor=clr,edgecolor=clr))
    for label,price,clr in vals:
        ax.axhline(price,color=clr,linestyle="--",alpha=.8,linewidth=1)
        ax.text(len(sample)-1,price," "+label+" "+format_px(price,sym),color=clr,va="bottom",ha="right",fontsize=9,fontweight="bold",
                bbox=dict(facecolor="#071521",edgecolor="none",alpha=.9,pad=1))
    # True historical extremes only: no synthetic liquidity zones.
    past=sample[:-1]
    hi=max(x[1] for x in past);lo=min(x[2] for x in past)
    ax.axhspan(hi-(hi-lo)*.035,hi,color="#ec4a67",alpha=.25)
    ax.axhspan(lo,lo+(hi-lo)*.035,color="#398fe8",alpha=.2)
    ax.axhline(hi,color="#fa6385",alpha=.6,linewidth=.9)
    ax.axhline(lo,color="#4d9ded",alpha=.7,linewidth=.9)
    ax.text(1,hi,"Попередній максимум",color="#ff91a8",fontsize=8,va="bottom")
    ax.text(1,lo,"Попередній мінімум",color="#87c0fc",fontsize=8,va="bottom")
    ax.set_xlim(-1,len(sample)+1)
    ax.set_title(f"{sym}  ·  M15",color="white",fontsize=11,loc="left",pad=11)
    ax.tick_params(colors="#abb6c5",labelsize=8)
    ax.grid(color="#29394b",alpha=.3)
    for side in ax.spines.values():side.set_color("#27394e")
    fd,path=tempfile.mkstemp(prefix="br_live_",suffix=".png")
    os.close(fd)
    try:fig.savefig(path,dpi=120,facecolor=fig.get_facecolor())
    finally:plt.close(fig)
    return path
