"""Penghubung: menjalankan metode GA / HC / GAHC dengan parameter yang sama."""
import time
from genetic_algorithm import genetic_algorithm
from hill_climbing import hill_climbing
from models import Result

DEFAULTS = dict(pop_size=80, generations=150, crossover_rate=0.85, mutation_rate=0.05,
                tournament_k=3, hc_iter=20000, hc_iter_after_ga=5000, patience=3000, hc_no_improve=5000)


def _solve(metode, sessions, rooms, seed, verbose, ref, **kw):
    track = kw.pop("track", False)
    p = {**DEFAULTS, **kw}
    ga_kw = dict(pop_size=p["pop_size"], generations=p["generations"],
                 crossover_rate=p["crossover_rate"], mutation_rate=p["mutation_rate"],
                 tournament_k=p["tournament_k"], seed=seed, verbose=verbose, track=track, seed_ref=ref)
    if metode == "GA":
        return genetic_algorithm(sessions, rooms, **ga_kw)
    if metode == "HC":
        return hill_climbing(sessions, rooms, p["hc_iter"], ref is None, p["patience"],
                             p["hc_no_improve"], initial=ref, seed=seed, verbose=verbose)
    if metode == "GAHC":
        t0 = time.perf_counter()
        a = genetic_algorithm(sessions, rooms, **ga_kw)
        b = hill_climbing(sessions, rooms, p["hc_iter_after_ga"], False, p["patience"], p["hc_no_improve"],
                          initial=a.chrom, seed=seed, verbose=verbose)
        return Result(b.chrom, b.cost, a.history + b.history, time.perf_counter() - t0, b.iterations,
                      dict(lineage=a.extra.get("lineage"), ga_cost=a.cost.total,
                           steps=b.extra.get("steps", [])))
    raise ValueError("metode harus GA, HC, atau GAHC")


def solve(metode, sessions, rooms, seed=1, verbose=False, ref=None, **kw):
    """ref=None  : murni dari jadwal acak.
    ref=jadwal : mode acuan -> populasi/titik awal dekat jadwal acuan + penalti perubahan."""
    from fitness import reference
    with reference(ref):
        return _solve(metode, sessions, rooms, seed, verbose, ref, **kw)
