"""Hill Climbing: terima neighbor hanya jika cost turun.
Neighbor: pindah hari+slot, pindah ruang, tukar waktu dua sesi, atau pindah slot.
Opsi random restart untuk keluar dari local optimum.
Berhenti dini jika cost = 0 atau tidak membaik selama `no_improve` iterasi."""
import random
import time
import config as C
from fitness import evaluate
from genetic_algorithm import random_schedule, _copy
from models import Result


def hill_climbing(sessions, rooms, max_iter=20000, restart=True, patience=3000,
                  no_improve=5000, initial=None, seed=None, verbose=False):
    rng = random.Random(seed)
    t0 = time.perf_counter()
    n, nr = len(sessions), len(rooms)
    cur = _copy(initial) if initial else random_schedule(rng, n, nr)
    cur_c = evaluate(cur, sessions, rooms)
    best, best_c = _copy(cur), cur_c
    history, stale, last_imp, used, steps = [], 0, 0, 0, []
    for it in range(max_iter):
        nb = _copy(cur)
        o, i = rng.random(), rng.randrange(n)
        label = ("pindah hari+slot" if o < 0.4 else "ganti ruang" if o < 0.65
                 else "tukar waktu 2 sesi" if o < 0.9 else "ganti slot")
        if o < 0.4:
            nb[i][0], nb[i][1] = rng.randrange(C.NUM_DAYS), rng.randrange(C.NUM_SLOTS)
        elif o < 0.65:
            nb[i][2] = rng.randrange(nr)
        elif o < 0.9:
            j = rng.randrange(n)
            nb[i][0], nb[j][0] = nb[j][0], nb[i][0]
            nb[i][1], nb[j][1] = nb[j][1], nb[i][1]
        else:
            nb[i][1] = rng.randrange(C.NUM_SLOTS)
        nb_c = evaluate(nb, sessions, rooms)
        if nb_c.total < cur_c.total:
            cur, cur_c, stale = nb, nb_c, 0
            steps.append((it + 1, nb_c.total, label))
            if cur_c.total < best_c.total:
                best, best_c = _copy(cur), cur_c
                last_imp = it
        else:
            stale += 1
        if restart and stale >= patience:
            cur = random_schedule(rng, n, nr)
            cur_c, stale = evaluate(cur, sessions, rooms), 0
        if it % 50 == 0:
            history.append(best_c.total)
            if verbose and it % 2000 == 0:
                print(f"[HC] iterasi {it:6d}  cost terbaik = {best_c.total}")
        used = it + 1
        # berhenti dini: cost sudah 0, atau tidak ada perbaikan selama no_improve iterasi
        if best_c.total == 0 or it - last_imp >= no_improve:
            break
    history.append(best_c.total)
    return Result(best, best_c, history, time.perf_counter() - t0, used, {"steps": steps})
