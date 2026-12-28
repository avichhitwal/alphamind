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

def simulate(prices, strategy="momentum", initial=100000, fee_bps=20, slippage_bps=10,
             lookback=20, hold=20, top=3, start=0, end=None, max_weight=1.0,
             cash_reserve=0.0, ml_scores=None, ml_threshold=0.55):
    if not 0 <= cash_reserve < 1:
        raise ValueError("cash_reserve must be in [0, 1)")
    if not 0 < max_weight <= 1:
        raise ValueError("max_weight must be in (0, 1]")
    end=len(prices)-1 if end is None else end
    n=len(prices[0]); cash=float(initial); shares=[0]*n
    cost=(fee_bps+slippage_bps)/10000
    curve=[(start,initial)]; trades=[]
    buy_hold_initialized=False

    for t in range(start,end):
        rebalance = strategy != "cash" and t >= lookback and (t-start)%hold == 0
        if rebalance:
            if strategy == "momentum":
                ranked=sorted(range(n),key=lambda j:(-(prices[t][j]/prices[t-lookback][j]-1),j))
                chosen=[j for j in ranked[:top] if prices[t][j]>prices[t-lookback][j]]
                periodic=True
            elif strategy in ("equal_weight", "equal_weight_buy_hold"):
                chosen=list(range(n)); periodic=False
            elif strategy == "equal_weight_rebalanced":
                chosen=list(range(n)); periodic=True
            elif strategy == "ml":
                if ml_scores is None or t not in ml_scores:
                    raise ValueError(f"no ML scores for decision day {t}")
                scores = ml_scores[t]
                if set(scores) != set(range(n)):
                    raise ValueError(f"ML scores for decision day {t} must contain exactly assets 0..{n-1}")
                ranked = sorted(scores, key=lambda j: (-scores[j], j))
                chosen = [j for j in ranked[:top] if scores[j] >= ml_threshold]
                periodic=True
            else:
                raise ValueError("unknown strategy")

            if strategy in ("equal_weight", "equal_weight_buy_hold") and buy_hold_initialized:
                rebalance=False

            if rebalance:
                signal_equity=cash+sum(shares[j]*prices[t][j] for j in range(n))
                investable=max(0.0,signal_equity*(1-cash_reserve))
                target_weight={j:min(max_weight,1.0/len(chosen)) for j in chosen}
                target_qty={j:math.floor(investable*target_weight[j]/prices[t][j]) for j in chosen}

                for j in range(n):
                    desired=target_qty.get(j,0)
                    if shares[j] > desired:
                        qty=shares[j]-desired
                        gross=qty*prices[t+1][j]; c=gross*cost
                        cash+=gross-c; shares[j]-=qty
                        trades.append([t+1,j,"sell",qty,prices[t+1][j],c])

                need=sum(max(0,target_qty[j]-shares[j])*prices[t+1][j] for j in chosen)*(1+cost)
                scale=min(1.0,cash/need) if need else 1.0

                for j in chosen:
                    desired=target_qty[j]
                    if shares[j] >= desired:
                        continue
                    qty=math.floor((desired-shares[j])*scale)
                    if qty <= 0:
                        continue
                    gross=qty*prices[t+1][j]; c=gross*cost
                    if gross+c <= cash+1e-9:
                        cash-=gross+c; shares[j]+=qty
                        trades.append([t+1,j,"buy",qty,prices[t+1][j],c])
                if not periodic:
                    buy_hold_initialized=True

        equity=cash+sum(shares[j]*prices[t+1][j] for j in range(n))
        assert cash>=-1e-7 and all(q>=0 for q in shares)
        curve.append((t+1,equity))

    values=[v for _,v in curve]
    returns=[b/a-1 for a,b in zip(values,values[1:])]
    peak=values[0]; dd=0
    for v in values:
        peak=max(peak,v); dd=min(dd,v/peak-1)
    ann=(values[-1]/values[0])**(252/max(1,len(returns)))-1
    vol=statistics.stdev(returns)*math.sqrt(252) if len(returns)>1 else 0
    sharpe=(statistics.mean(returns)*252)/vol if vol else None
    exit_cost=sum(shares[j]*prices[end][j]*cost for j in range(n))
    gross_traded=sum(r[3]*r[4] for r in trades)
    average_equity=sum(values)/len(values)
    turnover=gross_traded/average_equity if average_equity else 0.0
    return dict(strategy=strategy,start=start,end=end,initial=initial,final_mark=values[-1],
                final_net_liquidation=values[-1]-exit_cost,total_return=values[-1]/initial-1,
                net_liquidation_return=(values[-1]-exit_cost)/initial-1,
                annualized_mark_return=ann,max_drawdown=dd,annualized_volatility=vol,
                sharpe_zero_rate=sharpe,trade_count=len(trades),
                fees_and_slippage_paid=sum(r[-1] for r in trades),estimated_exit_cost=exit_cost,
                gross_traded=gross_traded,turnover=turnover,curve=curve,trades=trades)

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
