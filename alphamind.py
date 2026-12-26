"""AlphaMind v0.1 — deterministic synthetic paper-trading experiment. No live data/orders."""
import argparse, csv, json, math, random, statistics
from pathlib import Path

def market(seed=42, days=252, assets=12):
    rng=random.Random(seed)
    prices=[[100.0 for _ in range(assets)]]
    regimes=[(0.0005,0.009),(0.0009,0.015),(-0.0008,0.022),(0.0001,0.025)]
    for t in range(1,days+1):
        drift,vol=regimes[min(3,(t-1)*4//days)]
        common=rng.gauss(drift,vol)
        prices.append([max(1,p*math.exp(common+rng.gauss(0,vol*0.7))) for p in prices[-1]])
    return prices

def simulate(prices, strategy="momentum", initial=100000, fee_bps=20, slippage_bps=10, lookback=20, hold=20, top=3, start=0, end=None):
    end=len(prices)-1 if end is None else end
    n=len(prices[0]); cash=float(initial); shares=[0]*n
    cost=(fee_bps+slippage_bps)/10000
    curve=[(start,initial)]; trades=[]
    for t in range(start,end):
        if strategy!="cash" and t>=lookback and (t-start)%hold==0:
            if strategy=="momentum":
                ranked=sorted(range(n),key=lambda j:(-(prices[t][j]/prices[t-lookback][j]-1),j))
                chosen=[j for j in ranked[:top] if prices[t][j]>prices[t-lookback][j]]
            elif strategy=="equal_weight": chosen=list(range(n))
            else: raise ValueError("unknown strategy")
            signal_equity=cash+sum(shares[j]*prices[t][j] for j in range(n))
            target=signal_equity/len(chosen) if chosen else 0
            # Signal at close t, execute at next close as a conservative prototype convention.
            # All orders sized from information available at t; next prices are used only for fills.
            for j in range(n):
                if shares[j] and j not in chosen:
                    gross=shares[j]*prices[t+1][j]; c=gross*cost
                    cash+=gross-c; trades.append([t+1,j,"sell",shares[j],prices[t+1][j],c]); shares[j]=0
            for j in chosen:
                # Existing positions are not rebalanced: avoid hidden same-bar sizing lookahead.
                if shares[j]: continue
                budget=min(cash,target)
                qty=math.floor(budget/(prices[t][j]*(1+cost)))
                # Use fixed pre-trade notional budget; fill only if cash suffices at execution.
                gross=qty*prices[t+1][j]; c=gross*cost
                if qty and gross+c<=cash+1e-9:
                    cash-=gross+c; shares[j]=qty
                    trades.append([t+1,j,"buy",qty,prices[t+1][j],c])
        equity=cash+sum(shares[j]*prices[t+1][j] for j in range(n))
        assert cash>=-1e-7 and all(q>=0 for q in shares)
        curve.append((t+1,equity))
    # End mark only, no forced liquidation; report estimated liquidation cost separately.
    values=[v for _,v in curve]
    returns=[b/a-1 for a,b in zip(values,values[1:])]
    peak=values[0]; dd=0
    for v in values:
        peak=max(peak,v); dd=min(dd,v/peak-1)
    ann=(values[-1]/values[0])**(252/max(1,len(returns)))-1
    vol=statistics.stdev(returns)*math.sqrt(252) if len(returns)>1 else 0
    sharpe=(statistics.mean(returns)*252)/vol if vol else None
    exit_cost=sum(shares[j]*prices[end][j]*cost for j in range(n))
    return dict(strategy=strategy,start=start,end=end,initial=initial,final_mark=values[-1],final_net_liquidation=values[-1]-exit_cost,total_return=values[-1]/initial-1,annualized_mark_return=ann,max_drawdown=dd,annualized_volatility=vol,sharpe_zero_rate=sharpe,trade_count=len(trades),fees_and_slippage_paid=sum(r[-1] for r in trades),estimated_exit_cost=exit_cost,curve=curve,trades=trades)

def run(out, seeds, days=252, assets=12):
    out.mkdir(parents=True,exist_ok=True)
    summary=[]
    with (out/"equity_curves.csv").open("w",newline="") as f:
        w=csv.writer(f); w.writerow(["seed","strategy","day","equity"])
        for seed in seeds:
            p=market(seed,days,assets)
            for strategy in ("cash","equal_weight","momentum"):
                r=simulate(p,strategy)
                summary.append(dict(seed=seed,**{k:v for k,v in r.items() if k not in ("curve","trades")}))
                w.writerows([seed,strategy,t,v] for t,v in r["curve"])
    (out/"results.json").write_text(json.dumps(summary,indent=2))
    with (out/"summary.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0])); w.writeheader(); w.writerows(summary)
    manifest=dict(version="0.1",data="synthetic only; not investment evidence",seeds=list(seeds),days=days,assets=assets,strategies=["cash","equal_weight","momentum"],cost_model="20 bps fees + 10 bps slippage each side; combined notional cost",execution="next synthetic close, daily bars, fixed pre-trade sizing",risk_free_rate=0,annualization_days=252,benchmark="equal_weight is comparison only, not a market index",limitations=["synthetic close-only data","no dividends, taxes, volume, partial fills, corporate actions or live market data","end positions marked, estimated exit costs separate","no AI training or parameter optimization"])
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",default="runs/demo"); p.add_argument("--seeds",default="42,43,44,45,46")
    p.add_argument("--days",type=int,default=252); p.add_argument("--assets",type=int,default=12)
    a=p.parse_args()
    if a.days<40 or a.assets<3: p.error("days >= 40 and assets >= 3 required")
    run(Path(a.out),[int(s) for s in a.seeds.split(",")],a.days,a.assets)
