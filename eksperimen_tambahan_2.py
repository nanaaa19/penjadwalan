import sys, time, json, random, statistics as st, os, copy
sys.path.insert(0,'.')
os.environ['JADWAL_FINAL']='1'
import config as C, fitness, genetic_algorithm as GA, hill_climbing as HC, solver
from fitness import evaluate, reference
from data_loader import load
sessions, rooms, base = load(2)
N=len(sessions); NR=len(rooms)
def changed(ch,ref): return sum(g!=r for g,r in zip(ch,ref))

def greedy_repair(ref, sess):
    """Baseline: untuk tiap sesi yang terlibat pelanggaran hard, pindahkan HANYA sesi itu ke posisi
    (hari,slot,ruang) dengan F terkecil; ulangi sampai hard=0 (maks 100 langkah)."""
    t0=time.perf_counter(); cur=[g[:] for g in ref]
    with reference(ref):
        ev=0
        for _ in range(100):
            c=evaluate(cur,sess,rooms); ev+=1
            if c.hard==0: break
            # sesi yang terlibat bentrok (sesi kedua pada tiap pasangan)
            bad=involved(cur,sess)
            i=bad[0]; best=None
            for d in range(C.NUM_DAYS):
                for s in range(C.NUM_SLOTS):
                    for r in range(NR):
                        nb=[g[:] for g in cur]; nb[i]=[d,s,r]
                        cc=evaluate(nb,sess,rooms); ev+=1
                        key=(cc.hard,cc.soft)
                        if best is None or key<best[0]: best=(key,nb)
            cur=best[1]
    return cur, time.perf_counter()-t0, ev
def involved(ch,sess):
    seen={}; bad=[]
    for i,(s,(d,sl,r)) in enumerate(zip(sess,ch)):
        t=d*C.NUM_SLOTS+sl
        if d==C.FRIDAY and sl in C.FRIDAY_BLOCKED: bad.append(i)
        keys=[('D',o,t) for o in s.dosen]+[('R',r,t),('K',s.kelas,t)]
        for k in keys:
            if k in seen: bad.append(i)
            else: seen[k]=i
    return bad

def run_methods(ref, seeds=range(1,11)):
    res={}
    for m in ('GA','HC','GAHC'):
        rs=[]
        for sd in seeds:
            r=solver.solve(m,sessions,rooms,seed=sd,ref=ref)
            p=evaluate(r.chrom,sessions,rooms)
            with reference(ref): F=evaluate(r.chrom,sessions,rooms)
            rs.append(dict(hard=p.hard,S=p.soft,F=F.total,chg=changed(r.chrom,ref),sec=r.seconds))
        res[m]=dict(H0=sum(x['hard']==0 for x in rs),S=st.mean(x['S'] for x in rs),F=st.mean(x['F'] for x in rs),
                    chg=st.mean(x['chg'] for x in rs),sec=st.mean(x['sec'] for x in rs),
                    chg_min=min(x['chg'] for x in rs),chg_max=max(x['chg'] for x in rs))
    return res

out={}
# ---- baseline pada jadwal acuan asli ----
g,sec,ev=greedy_repair(base,sessions)
with reference(base): F=evaluate(g,sessions,rooms)
p=evaluate(g,sessions,rooms)
out['baseline_asli']=dict(hard=p.hard,S=p.soft,F=F.total,chg=changed(g,base),sec=sec,evals=ev)
print('baseline asli',out['baseline_asli'])

# ---- variasi jadwal acuan: sisipkan bentrok pada jadwal layak ----
clean=solver.solve('HC',sessions,rooms,seed=1,ref=None).chrom
assert evaluate(clean,sessions,rooms).total==0
def inject(kind,k,seed):
    rng=random.Random(seed); ch=[g[:] for g in clean]; used=set()
    for _ in range(k):
        for _try in range(1000):
            i=rng.randrange(N); j=rng.randrange(N)
            if i==j or i in used or j in used: continue
            si,sj=sessions[i],sessions[j]
            if kind=='dosen' and set(si.dosen)&set(sj.dosen) and si.kelas!=sj.kelas:
                ch[i][0],ch[i][1]=ch[j][0],ch[j][1]
            elif kind=='ruang' and not (set(si.dosen)&set(sj.dosen)) and si.kelas!=sj.kelas:
                ch[i]=ch[j][:]
            elif kind=='kelas' and si.kelas==sj.kelas and not (set(si.dosen)&set(sj.dosen)):
                ch[i][0],ch[i][1]=ch[j][0],ch[j][1]
            elif kind=='jumat':
                ch[i][0],ch[i][1]=C.FRIDAY,C.LUNCH_SLOT; j=i
            else: continue
            used.add(i); used.add(j); break
    return ch
vars_=[('1 bentrok dosen','dosen',1),('2 bentrok dosen','dosen',2),('4 bentrok dosen','dosen',4),
       ('1 bentrok ruangan','ruang',1),('1 bentrok kelas','kelas',1),('1 sesi pada salat Jumat','jumat',1)]
out['variasi']=[]
for name,kind,k in vars_:
    ref=inject(kind,k,2026+k)
    c0=evaluate(ref,sessions,rooms)
    r=run_methods(ref)
    g,sec,ev=greedy_repair(ref,sessions)
    with reference(ref): F=evaluate(g,sessions,rooms)
    p=evaluate(g,sessions,rooms)
    b=dict(hard=p.hard,S=p.soft,F=F.total,chg=changed(g,ref),sec=sec)
    out['variasi'].append(dict(name=name,H0=c0.hard,S0=c0.soft,metode=r,baseline=b))
    print(name,'H0',c0.hard,'S0',c0.soft,{m:(round(v['S'],1),round(v['F'],1),v['chg'],v['H0']) for m,v in r.items()},'base',b)
# ---- sensitivitas bobot ----
out['sens']=[]
for wt,wr in ((0,0),(10,5),(30,15),(60,30),(100,50)):
    C.W_REF_TIME,C.W_REF_ROOM=wt,wr
    r=run_methods(base)
    out['sens'].append(dict(wt=wt,wr=wr,metode=r))
    print('bobot',wt,wr,{m:(round(v['S'],1),round(v['F'],1),round(v['chg'],1),v['chg_min'],v['chg_max']) for m,v in r.items()})
C.W_REF_TIME,C.W_REF_ROOM=30,15
json.dump(out,open('output/hasil2.json','w'),ensure_ascii=False)
