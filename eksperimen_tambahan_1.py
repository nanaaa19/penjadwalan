import sys, time, json, random, statistics as st, os
sys.path.insert(0,'.')
os.environ['JADWAL_FINAL']='1'
import config as C, fitness, genetic_algorithm as GA, hill_climbing as HC, solver
from fitness import evaluate, reference
from data_loader import load
sessions, rooms, base = load(2)
N=len(sessions)

# ---- instrumentasi (tanpa mengubah logika) ----
class T: pass
S=T()
def reset():
    S.ga=0; S.hc=0; S.restart_calls=0; S.first=None; S.t0=time.perf_counter()
orig_eval=fitness.evaluate
def mk(kind):
    def f(ch,s,r):
        c=orig_eval(ch,s,r)
        if kind=='ga': S.ga+=1
        else: S.hc+=1
        if S.first is None and c.hard==0:
            S.first=(S.ga+S.hc, time.perf_counter()-S.t0)
        return c
    return f
GA.evaluate=mk('ga'); HC.evaluate=mk('hc')
orig_rs=HC.random_schedule
def rs(*a,**k):
    S.restart_calls+=1; return orig_rs(*a,**k)
HC.random_schedule=rs

def changed(ch,ref): return sum(g!=r for g,r in zip(ch,ref))
def run(metode, seed, ref, **kw):
    reset()
    r=solver.solve(metode,sessions,rooms,seed=seed,ref=ref,**kw)
    pure=orig_eval(r.chrom,sessions,rooms)
    with reference(ref):
        F=orig_eval(r.chrom,sessions,rooms) if ref else pure
    restarts = max(0,S.restart_calls-(1 if (metode=='HC' and ref is None) else 0)) if metode=='HC' else 0
    return dict(metode=metode,seed=seed,hard=pure.hard,S=pure.soft,cost=pure.total,F=F.total,
                R=F.total-pure.total,changed=changed(r.chrom,ref) if ref else None,
                sec=r.seconds,evals_ga=S.ga,evals_hc=S.hc,restarts=restarts,
                first_evals=S.first[0] if S.first else None,first_sec=S.first[1] if S.first else None,
                iters=r.iterations)
out={}
# ---- 1. per-seed, kedua mode ----
per=[]
for mode,ref in (('murni',None),('acuan',base)):
    for m in ('GA','HC','GAHC'):
        for sd in range(1,11):
            d=run(m,sd,ref); d['mode']=mode; per.append(d)
out['per_seed']=per
json.dump(out,open('output/hasil1.json','w'))
print('selesai per-seed',len(per))
