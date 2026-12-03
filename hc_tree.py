"""Pohon pencarian Simple Hill Climbing (first-improvement).
Di tiap level dibangkitkan N neighbor (N1..Nn). Neighbor dicoba berurutan; yang pertama
lebih baik DITERIMA, yang dicoba tapi tidak lebih baik DITOLAK, sisanya TIDAK DICOBA.
Contoh: python hc_tree.py --blok 1 --kelas 24A --seed 1 --levels 6"""
import argparse
import os
import random
import textwrap
import config as C
from data_loader import bloks, load
from fitness import evaluate
from genetic_algorithm import random_schedule, _copy


def mk_codes(sessions):
    return {n: f"MK{i + 1}" for i, n in enumerate(sorted({s.mk for s in sessions}))}


def bad_ids(ch, ss, rooms):
    """Sesi yang sedang melanggar hard constraint (dipakai untuk neighbor terarah)."""
    bad = set()
    for i, (d, sl, r) in enumerate(ch):
        if d == C.FRIDAY and sl in C.FRIDAY_BLOCKED:
            bad.add(i)
        for j in range(i + 1, len(ch)):
            if (d, sl) == (ch[j][0], ch[j][1]) and (
                    r == ch[j][2] or ss[i].kelas == ss[j].kelas or set(ss[i].dosen) & set(ss[j].dosen)):
                bad.update((i, j))
    if not bad:   # tidak ada pelanggaran hard -> arahkan ke sesi yang kena penalti soft
        bad.update(i for i, (d, sl, r) in enumerate(ch)
                   if sl >= C.AFTERNOON_START or sl == C.LUNCH_SLOT or not rooms[r].startswith(C.HOME_BUILDING))
    return list(bad)


def neighbor(ch, ss, rooms, rng, cd):
    nb, bad = _copy(ch), bad_ids(ch, ss, rooms)
    i = rng.choice(bad) if bad and rng.random() < 0.8 else rng.randrange(len(ss))
    s, o = ss[i], rng.random()
    tag = f"{cd[s.mk]} {s.kelas}"
    if o < 0.5:
        d, sl = rng.randrange(C.NUM_DAYS), rng.randrange(C.NUM_SLOTS)
        nb[i][0], nb[i][1] = d, sl
        return nb, f"{tag}\n→ {C.DAYS[d]} {C.TIMES[sl]}"
    if o < 0.75:
        r = rng.randrange(len(rooms))
        nb[i][2] = r
        return nb, f"{tag}\n→ ruang {rooms[r]}"
    j = rng.randrange(len(ss))
    for k in (0, 1):
        nb[i][k], nb[j][k] = nb[j][k], nb[i][k]
    return nb, f"Tukar waktu\n{tag} ↔ {cd[ss[j].mk]} {ss[j].kelas}"


def trace(sessions, rooms, seed=1, n_neighbors=6, max_levels=6):
    rng, cd = random.Random(seed), mk_codes(sessions)
    cur = random_schedule(rng, len(sessions), len(rooms))
    cur_c = evaluate(cur, sessions, rooms).total
    root, levels, end = cur_c, [], "batas level tercapai"
    for _ in range(max_levels):
        nbs = []
        for _ in range(n_neighbors):
            nb, desc = neighbor(cur, sessions, rooms, rng, cd)
            nbs.append(dict(chrom=nb, desc=desc, cost=evaluate(nb, sessions, rooms).total, status="tidak dicoba"))
        acc = None
        for k, x in enumerate(nbs):
            if x["cost"] < cur_c:
                x["status"], acc = "diterima", k
                break
            x["status"] = "ditolak"
        levels.append(dict(nbs=nbs, acc=acc))
        if acc is None:
            end = "optimum lokal (tidak ada neighbor lebih baik)"
            break
        cur, cur_c = nbs[acc]["chrom"], nbs[acc]["cost"]
        if cur_c == 0:
            end = "tujuan (cost = 0)"
            break
    return root, levels, end, cd


def render(root, levels, end, cd, target, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    n, L, w, h, gap = len(levels[0]["nbs"]), len(levels), 0.86, 0.34, 1.15
    fig, ax = plt.subplots(figsize=(n * 2.1 + 1.2, (L + 1) * 2.0 + 1.0))
    ax.axis("off")
    ax.set_xlim(-1.3, n - 0.3)
    ax.set_ylim(-(L + 0.75) * gap, 0.7)
    G, GR = "#1a7a5c", "#9a9a9a"

    def box(x, y, text, cost, st, style):
        fc, ec, ls, lw, tc = {"acc": ("#d1ece0", G, "-", 1.8, "black"), "rej": ("#efeeea", "#777", "-", 1.0, "black"),
                              "no": ("white", "#bbb", "--", 1.0, GR), "root": ("#e5e4df", "#666", "-", 1.2, "black")}[style]
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.04",
                                    fc=fc, ec=ec, ls=ls, lw=lw))
        ax.text(x, y, text, ha="center", va="center", fontsize=6.5, color=tc, fontweight="bold" if style != "no" else "normal")
        ax.text(x - w / 2, y + h / 2 + 0.03, f"({cost})", fontsize=7, color=tc, va="bottom")
        col = {"acc": G, "rej": "#c0392b", "no": GR, "root": "#666"}[style]
        if st:
            ax.text(x, y - h / 2 - 0.05, st, fontsize=6.5, color=col, ha="center", va="top",
                    fontweight="bold" if style == "acc" else "normal")

    px, py = (n - 1) / 2, 0.0
    box(px, py, "Kondisi awal\n(acak)", root, "", "root")
    ax.text(-1.25, py, "Awal", fontsize=8, color="#777", va="center")
    for li, lv in enumerate(levels):
        cy = -(li + 1) * gap
        ax.text(-1.25, cy, f"Level {li + 1}", fontsize=8, color="#777", va="center")
        for k, x in enumerate(lv["nbs"]):
            on = k == lv["acc"]
            ax.plot([px, k], [py - h / 2, cy + h / 2], color=G if on else "#ccc", lw=2.2 if on else 0.8,
                    ls="-" if on else "--", zorder=1)
            t = 0.38
            ax.text(px + (k - px) * t, (py - h / 2) + (cy + h / 2 - py + h / 2) * t, f"N{k + 1}", fontsize=6.5,
                    ha="center", va="center", bbox=dict(fc="white", ec="none", pad=0.6), zorder=2)
            st = {"diterima": "DITERIMA", "ditolak": "ditolak", "tidak dicoba": "tidak dicoba"}[x["status"]]
            style = {"diterima": "acc", "ditolak": "rej", "tidak dicoba": "no"}[x["status"]]
            if on and x["cost"] == 0:
                st = "DITERIMA\ntujuan (h = 0)"
            box(k, cy, x["desc"], x["cost"], st, style)
        if lv["acc"] is None:
            ax.text((n - 1) / 2, cy - h / 2 - 0.42, "Optimum lokal: tidak ada neighbor yang lebih baik", fontsize=8,
                    color="#c0392b", ha="center")
        else:
            px, py = lv["acc"], cy
    legend = "   ".join(f"{v} = {k}" for k, v in cd.items())
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.text(0.01, 0.005, f"Berhenti: {end}.   Keterangan: {legend}", fontsize=7, color="#555", wrap=True)
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    return fig


def best_seed(sessions, rooms, levels=6, n=6, lo=3, hi=6):
    """Cari seed (1..400) yang pohonnya mencapai cost 0. Return (seed, jumlah_level_maks).
    Jika tidak ada dalam `levels`, level dinaikkan sampai 10."""
    for lv_max in (levels, max(levels, 10)):
        cand = []
        for sd in range(1, 401):
            _, lv, end, _ = trace(sessions, rooms, sd, n, lv_max)
            if end.startswith("tujuan"):
                if lo <= len(lv) <= max(hi, lv_max if lv_max > levels else hi):
                    return sd, lv_max
                cand.append((len(lv), sd))
        if cand:
            return min(cand)[1], lv_max
    return 1, levels


def build(blok=None, kelas="24A", seed=1, levels=6, n=6):
    blok = blok or bloks()[0]
    sessions, rooms, _ = load(blok)
    if kelas and kelas != "semua":
        sessions = [s for s in sessions if s.kelas == kelas]
    if str(seed) == "auto":
        seed, levels = best_seed(sessions, rooms, levels, n)
    root, lv, end, cd = trace(sessions, rooms, seed, n, levels)
    title = f"Simple Hill Climbing – Blok {blok}, kelas {kelas} ({len(sessions)} sesi kuliah, seed {seed})"
    return render(root, lv, end, cd, 0, title), root, lv, end


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--blok", type=int, default=None)
    ap.add_argument("--kelas", default=None, help="mis. 24B (kosong = kelas pertama)")
    ap.add_argument("--seed", default="126", help="angka, atau auto = cari seed yang mencapai cost 0")
    ap.add_argument("--semua", action="store_true", help="buat pohon untuk 24A-24D di Blok 1 dan Blok 2")
    ap.add_argument("--levels", type=int, default=6)
    ap.add_argument("--neighbors", type=int, default=6)
    a = ap.parse_args()
    os.makedirs("output", exist_ok=True)
    if a.semua:
        jobs = [(b, k, "auto") for b in bloks() for k in sorted({s.kelas for s in load(b)[0]})]
    else:
        b = a.blok or bloks()[0]
        jobs = [(b, a.kelas or sorted({s.kelas for s in load(b)[0]})[0], a.seed)]
    for b, k, sd in jobs:
        fig, root, lv, end = build(b, k, sd, a.levels, a.neighbors)
        ss = fig._suptitle.get_text().split("seed ")[-1].rstrip(")")
        path = f"output/pohon_hc_blok{b}_{k}_seed{ss}.png"
        fig.savefig(path, dpi=150)
        print(f"Blok {b} {k} seed {ss}: cost awal {root} -> {end} ({len(lv)} level)  => {path}")
