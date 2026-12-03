"""Jalankan satu metode dan tampilkan jadwal.
Contoh: python main.py --blok 1 --metode GAHC --seed 1
Default memakai jadwal acuan sebagai acuan (hasil mirip jadwal acuan, bentrok diperbaiki).
Tambahkan --tanpa-acuan untuk optimasi murni dari jadwal acak."""
import argparse
import csv
import os
import config as C
from data_loader import HAS_FINAL, bloks, load
from fitness import evaluate, conflicts, kesamaan, perbedaan
from solver import solve


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blok", type=int, default=None, help="kosong = blok pertama di file data")
    ap.add_argument("--metode", default="GAHC", choices=["GA", "HC", "GAHC"])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--tanpa-acuan", action="store_true")
    a = ap.parse_args()
    sessions, rooms, base = load(a.blok)
    a.blok = a.blok or bloks()[0]
    b = evaluate(base, sessions, rooms)
    nama = "jadwal acuan" if HAS_FINAL else "jadwal awal (acak)"
    print(f"Baseline {nama} : cost={b.total} hard={b.hard} soft={b.soft}")
    pakai_acuan = HAS_FINAL and not a.tanpa_acuan
    r = solve(a.metode, sessions, rooms, seed=a.seed, verbose=True, ref=base if pakai_acuan else None)
    p = evaluate(r.chrom, sessions, rooms)          # cost murni (tanpa penalti acuan)
    mode = "acuan jadwal acuan" if pakai_acuan else "murni (acak)"
    print(f"\n{a.metode} [{mode}] seed {a.seed}: cost={p.total} hard={p.hard} soft={p.soft} "
          f"fitness={p.fitness:.5f} waktu={r.seconds:.2f}s iterasi HC={r.iterations}")
    if HAS_FINAL:
        k = kesamaan(r.chrom, base)
        print(f"Kesamaan dengan jadwal acuan: hari+jam {k['waktu']:.1f}% | hari+jam+ruang {k['lengkap']:.1f}% "
              f"({k['sama_lengkap']}/{k['n']} sesi identik)")
        diff = perbedaan(r.chrom, base, sessions, rooms)
        if diff and len(diff) <= 12:
            print("Sesi yang berbeda dari jadwal acuan:")
            for d in diff:
                print(" -", d)
    else:
        print(f"Perbaikan dari jadwal awal: cost {b.total} -> {p.total} (hard {b.hard} -> {p.hard}, soft {b.soft} -> {p.soft})")
    cf = conflicts(r.chrom, sessions, rooms)
    print("Konflik hard:", "tidak ada" if not cf else "")
    for c in cf:
        print(" -", c)
    rows = sorted(((s.kelas, g[0], g[1], s.mk, "&".join(s.dosen), rooms[g[2]])
                   for s, g in zip(sessions, r.chrom)))
    os.makedirs("output", exist_ok=True)
    path = f"output/jadwal_blok{a.blok}_{a.metode}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Kelas", "Hari", "Jam", "Mata Kuliah", "Dosen", "Ruangan"])
        for k_, d, s, mk, dos, rm in rows:
            w.writerow([k_, C.DAYS[d], f"{C.TIMES[s]}-{C.ENDS[s]}", mk, dos, rm])
    print("Jadwal disimpan di", path)
    for kls in sorted({x[0] for x in rows}):
        print(f"\n== {kls} ==")
        for k_, d, s, mk, dos, rm in rows:
            if k_ == kls:
                print(f"{C.DAYS[d]:7} {C.TIMES[s]}-{C.ENDS[s]}  {mk:38} {dos:10} {rm}")


if __name__ == "__main__":
    main()
