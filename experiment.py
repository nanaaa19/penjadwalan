"""Eksperimen: GA vs HC vs GA+HC, tanpa acuan (murni) dan dengan acuan jadwal acuan.
Cost yang dilaporkan = cost murni (hard x 1000 + soft), supaya kedua mode bisa dibandingkan.
Contoh: python experiment.py --blok 1 --runs 10 --plot"""
import argparse
import csv
import os
import statistics as st
from data_loader import HAS_FINAL, bloks, load
from fitness import evaluate, kesamaan, reference
from solver import solve

METODE = ["GA", "HC", "GAHC"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blok", type=int, default=None, help="kosong = blok pertama di file data")
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--plot", action="store_true", help="simpan grafik konvergensi (perlu matplotlib)")
    a = ap.parse_args()
    sessions, rooms, base = load(a.blok)
    a.blok = a.blok or bloks()[0]
    b = evaluate(base, sessions, rooms)
    os.makedirs("output", exist_ok=True)
    rows, hist, per_seed = [], {}, []
    print(f"{'Metode':14}{'Rata2':>8}{'Std':>7}{'Min':>6}{'Max':>6}{'Hard':>6}{'Hard=0':>8}{'Sama acuan':>12}{'Waktu(s)':>10}")
    for acuan in ((False, True) if HAS_FINAL else (False,)):
        for m in METODE:
            rs = [solve(m, sessions, rooms, seed=s, ref=base if acuan else None) for s in range(1, a.runs + 1)]
            pl = [evaluate(r.chrom, sessions, rooms) for r in rs]
            for sd, r, x in zip(range(1, a.runs + 1), rs, pl):     # hasil per seed (untuk laporan)
                with reference(base if acuan else None):
                    f_obj = evaluate(r.chrom, sessions, rooms).total
                per_seed.append(dict(mode="acuan" if acuan else "murni", metode=m, seed=sd, hard=x.hard, soft=x.soft,
                                     cost=x.total, R=f_obj - x.total, F=f_obj,
                                     sesi_berubah=sum(g != b0 for g, b0 in zip(r.chrom, base)),
                                     waktu=round(r.seconds, 3), iterasi_hc=r.iterations))
            c = [x.total for x in pl]
            name = m + ("+acuan" if acuan else "")
            row = dict(metode=name, rata2=st.mean(c), std=st.pstdev(c), min=min(c), max=max(c),
                       hard=st.mean(x.hard for x in pl), sukses=sum(x.hard == 0 for x in pl) / a.runs,
                       sama_acuan=st.mean(kesamaan(r.chrom, base)["lengkap"] for r in rs),
                       waktu=st.mean(r.seconds for r in rs))
            rows.append(row)
            best_run = min(rs, key=lambda r: r.cost.total)          # percobaan dengan cost terbaik (seed terkecil bila sama)
            hist[name] = (best_run.history, best_run.iterations, m)
            print(f"{name:14}{row['rata2']:8.1f}{row['std']:7.1f}{row['min']:6}{row['max']:6}"
                  f"{row['hard']:6.2f}{row['sukses']:8.0%}" + (f"{row['sama_acuan']:11.1f}%" if HAS_FINAL else f"{'-':>12}") + f"{row['waktu']:10.2f}")
    print(f"Baseline {'jadwal acuan' if HAS_FINAL else 'jadwal awal (acak)'}: cost={b.total} (hard={b.hard}, soft={b.soft})")
    with open(f"output/eksperimen_blok{a.blok}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    with open(f"output/eksperimen_per_seed_blok{a.blok}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=per_seed[0].keys())
        w.writeheader()
        w.writerows(per_seed)
    if a.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from solver import DEFAULTS
        pop, gens = DEFAULTS["pop_size"], DEFAULTS["generations"]

        def sumbu_evaluasi(m, h, iters):
            """Ubah indeks riwayat menjadi jumlah evaluasi fungsi tujuan kumulatif.
            GA : riwayat dicatat per generasi, populasi dievaluasi penuh tiap generasi (pop x (generasi+1) evaluasi).
            HC : riwayat dicatat tiap 50 iterasi; satu evaluasi per iterasi + 1 evaluasi jadwal awal.
            GAHC: bagian GA, lalu bagian HC yang digeser sebesar evaluasi GA."""
            def ga_x(n): return [pop * (i + 1) for i in range(n)]
            def hc_x(n, off): return [off + 50 * i + 2 for i in range(n - 1)] + [off + iters + 1]
            if m == "GA":
                return ga_x(len(h))
            if m == "HC":
                return hc_x(len(h), 0)
            n_ga = gens + 1
            return ga_x(n_ga) + hc_x(len(h) - n_ga, pop * (gens + 1))

        fig, ax = plt.subplots(figsize=(7, 4.6))
        for name, (h, iters, m) in hist.items():
            # GA dan GA+HC berimpit pada tahap GA; GA digambar tebal-transparan agar kedua kurva tetap terlihat
            kw = dict(lw=4, alpha=0.45) if m == "GA" else dict(lw=1.6, ls="--" if m == "GAHC" else "-")
            ax.plot(sumbu_evaluasi(m, h, iters), h, label=name, **kw)
        ax.set_yscale("symlog")
        ax.set_xlabel("Jumlah evaluasi fungsi tujuan")
        ax.set_ylabel("Cost terbaik (objektif)")
        ax.legend()
        fig.tight_layout()
        fig.savefig(f"output/konvergensi_blok{a.blok}.png", dpi=150)


if __name__ == "__main__":
    main()
