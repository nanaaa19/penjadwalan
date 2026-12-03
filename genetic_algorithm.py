"""Algoritma Genetika: tournament selection, uniform crossover, mutasi, elitisme."""
import random
import time
import config as C
from fitness import evaluate
from models import Result


def random_gene(rng, n_rooms):
    return [rng.randrange(C.NUM_DAYS), rng.randrange(C.NUM_SLOTS), rng.randrange(n_rooms)]


def random_schedule(rng, n, n_rooms):
    return [random_gene(rng, n_rooms) for _ in range(n)]


def _copy(ch):
    return [g[:] for g in ch]


def _mutate(ch, rng, rate, n_rooms):
    n = 0
    for g in ch:
        if rng.random() < rate:
            n += 1
            f = rng.random()
            if f < 0.4:
                g[0], g[1] = rng.randrange(C.NUM_DAYS), rng.randrange(C.NUM_SLOTS)
            elif f < 0.7:
                g[1] = rng.randrange(C.NUM_SLOTS)
            elif f < 0.85:
                g[0] = rng.randrange(C.NUM_DAYS)
            else:
                g[2] = rng.randrange(n_rooms)
    return n


def genetic_algorithm(sessions, rooms, pop_size=80, generations=150, crossover_rate=0.85,
                      mutation_rate=0.05, tournament_k=3, elite=2, seed=None, verbose=False,
                      track=False, seed_ref=None):
    """track=True -> mencatat silsilah tiap individu di Result.extra["lineage"]."""
    rng = random.Random(seed)
    t0 = time.perf_counter()
    n, nr = len(sessions), len(rooms)
    pop = [random_schedule(rng, n, nr) for _ in range(pop_size)]
    if seed_ref is not None:     # separuh populasi awal = variasi kecil dari jadwal acuan
        for i in range(pop_size // 2):
            c = _copy(seed_ref)
            _mutate(c, rng, 0.1, nr)
            pop[i] = c
    costs = [evaluate(c, sessions, rooms) for c in pop]
    ids = list(range(pop_size))
    recs = [dict(gen=0, parents=[], kind="init", mut=0, cost=costs[i].total)
            for i in range(pop_size)] if track else None
    best, best_cost, best_id, history = None, None, None, []

    def update():
        nonlocal best, best_cost, best_id
        for i, (c, e) in enumerate(zip(pop, costs)):
            if best_cost is None or e.total < best_cost.total:
                best, best_cost, best_id = _copy(c), e, ids[i]

    def tournament():
        k = rng.randrange(pop_size)
        for _ in range(tournament_k - 1):
            m = rng.randrange(pop_size)
            if costs[m].total < costs[k].total:
                k = m
        return k

    for gen in range(generations):
        update()
        history.append(best_cost.total)
        if verbose and gen % 10 == 0:
            print(f"[GA] generasi {gen:4d}  cost terbaik = {best_cost.total}")
        order = sorted(range(pop_size), key=lambda i: costs[i].total)
        new_pop = [_copy(pop[i]) for i in order[:elite]]
        new_ids = []
        for i in order[:elite]:
            if track:
                recs.append(dict(gen=gen + 1, parents=[ids[i]], kind="elit", mut=0, cost=costs[i].total))
            new_ids.append(len(recs) - 1 if track else -1)
        while len(new_pop) < pop_size:
            ia, ib = tournament(), tournament()
            a, b = pop[ia], pop[ib]
            if rng.random() < crossover_rate:
                child = [(x if rng.random() < 0.5 else y)[:] for x, y in zip(a, b)]
                kind, par = "cross", [ids[ia], ids[ib]]
            else:
                child, kind, par = _copy(a), "clone", [ids[ia]]
            m = _mutate(child, rng, mutation_rate, nr)
            new_pop.append(child)
            if track:
                recs.append(dict(gen=gen + 1, parents=par, kind=kind, mut=m, cost=None))
            new_ids.append(len(recs) - 1 if track else -1)
        pop, ids = new_pop, new_ids
        costs = [evaluate(c, sessions, rooms) for c in pop]
        if track:
            for i, e in zip(ids, costs):
                recs[i]["cost"] = e.total
    update()
    history.append(best_cost.total)
    res = Result(best, best_cost, history, time.perf_counter() - t0)
    if track:
        res.extra["lineage"] = dict(recs=recs, best_id=best_id)
    return res
