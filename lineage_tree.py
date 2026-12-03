"""Pohon keturunan (silsilah) jadwal akhir pada metode GA + Hill Climbing.
Atas = turunan, bawah = leluhur:
  jadwal akhir  <-  langkah-langkah Hill Climbing  <-  individu terbaik GA  <-  induk (crossover)  <- ...
Contoh: python lineage_tree.py --blok 1 --seed 1 --depth 3"""
import argparse
import os
from data_loader import bloks, load
from solver import solve

KIND = {"cross": "crossover", "clone": "salinan", "init": "populasi awal (acak)"}


def _collapse(recs, rid):
    stay = 0
    while recs[rid]["kind"] == "elit":      # elitisme = salinan yang sama, ikuti ke asalnya
        rid, stay = recs[rid]["parents"][0], stay + 1
    return rid, stay


def build(recs, rid, depth):
    rid, stay = _collapse(recs, rid)
    r = recs[rid]
    node = dict(gen=r["gen"], cost=r["cost"], kind=r["kind"], mut=r["mut"], stay=stay, kids=[], cut=False)
    if r["kind"] == "init":
        return node
    if depth == 0:
        node["cut"] = True
        return node
    uniq = list(dict.fromkeys(r["parents"]))
    node["same"] = len(r["parents"]) == 2 and len(uniq) == 1
    node["kids"] = [build(recs, p, depth - 1) for p in uniq]
    return node


def _layout(node, depth, nxt):
    """x = rata-rata anak; daun diberi posisi berurutan."""
    node["y"] = depth
    if not node["kids"]:
        node["x"] = nxt[0]
        nxt[0] += 1
    else:
        for k in node["kids"]:
            _layout(k, depth + 1, nxt)
        node["x"] = sum(k["x"] for k in node["kids"]) / len(node["kids"])


def _walk(node):
    yield node
    for k in node["kids"]:
        yield from _walk(k)


def render(res, depth=3, title=""):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    lin, steps = res.extra["lineage"], res.extra.get("steps", [])
    root = build(lin["recs"], lin["best_id"], depth)
    _layout(root, 0, [0])
    leaves = max(n["x"] for n in _walk(root)) + 1
    shown = steps[-3:][::-1]                       # 3 langkah HC terakhir, terbaru di atas
    top = 1 + len(shown) + (1 if len(steps) > len(shown) else 0) + (0 if steps else 1)
    W, Hh, gx, gy = 1.95, 0.66, 2.15, 1.2
    cx = root["x"]
    half = max(leaves, 3) * gx / 2 + W
    fig, ax = plt.subplots(figsize=(max(half * 1.5, 9), (top + depth + 1) * 1.25 + 1.4))
    ax.axis("off")
    ax.set_xlim(cx * gx - half, cx * gx + half)
    ax.set_ylim(-(top + depth + 0.6) * gy, 0.9)
    BL, GR, GY = "#2f5bea", "#1a7a5c", "#888"

    def box(x, y, txt, fc, ec, ls="-", lw=1.2, tc="black", bold=False):
        ax.add_patch(FancyBboxPatch((x * gx - W / 2, y * -gy - Hh / 2), W, Hh, boxstyle="round,pad=0,rounding_size=0.05",
                                    fc=fc, ec=ec, ls=ls, lw=lw, zorder=3))
        ax.text(x * gx, y * -gy, txt, ha="center", va="center", fontsize=6.8, color=tc,
                fontweight="bold" if bold else "normal", zorder=4)

    def line(x1, y1, x2, y2, c, lw=1.3, label=None):
        ax.plot([x1 * gx, x2 * gx], [y1 * -gy - Hh / 2, y2 * -gy + Hh / 2], color=c, lw=lw, zorder=1)
        if label:
            ax.text((x1 + x2) / 2 * gx, (y1 * -gy - Hh / 2 + y2 * -gy + Hh / 2) / 2, label, fontsize=6, ha="center",
                    va="center", color=c, bbox=dict(fc="white", ec="none", pad=0.5), zorder=2)

    # --- bagian atas: hasil akhir dan langkah Hill Climbing
    row = 0
    box(cx, row, f"JADWAL AKHIR\ncost {res.cost.total}", "#1a7a5c", "#1a7a5c", tc="white", bold=True)
    prev = row
    ax.text(cx * gx - W / 2 - 0.15, 0, "Hasil", ha="right", va="center", fontsize=8, color=GY)
    if steps:
        for it, c, lab in shown:
            row += 1
            box(cx, row, f"HC iterasi {it}\n{lab} → cost {c}", "#d1ece0", GR)
            line(cx, prev, cx, row, GR, 2)
            prev = row
        if len(steps) > len(shown):
            row += 1
            box(cx, row, f"… {len(steps) - len(shown)} langkah HC\nsebelumnya", "white", GR, "--", tc=GY)
            line(cx, prev, cx, row, GR, 1.2)
            prev = row
        ax.text(cx * gx - W / 2 - 0.15, -(1 + len(shown) / 2) * gy, "Hill Climbing", ha="right", va="center", fontsize=8, color=GY)
    else:
        row += 1
        box(cx, row, "HC tidak menemukan\nperbaikan", "white", GR, "--", tc=GY)
        line(cx, prev, cx, row, GR, 1.2)
        prev = row
    # --- bagian bawah: silsilah GA
    base = row + 1
    for n in _walk(root):
        n["y"] += base
    ax.text(cx * gx - W / 2 - 0.15, base * -gy, "GA (silsilah)", ha="right",
            va="center", fontsize=8, color=GY)
    line(cx, prev, cx, base, BL, 2)

    def draw(n):
        if n["kind"] == "init":
            t, fc, ec, ls = f"Gen {n['gen']} · cost {n['cost']}\npopulasi awal (acak)", "#efeeea", GY, "-"
        else:
            t = f"Gen {n['gen']} · cost {n['cost']}\n{KIND[n['kind']]}" + (f" + mutasi {n['mut']} gen" if n["mut"] else "")
            if n["stay"]:
                t += f"\nbertahan {n['stay']} gen (elitisme)"
            fc, ec, ls = ("#e6ecff", BL, "--" if n["cut"] else "-")
            if n["cut"]:
                t += "\n… leluhur lebih jauh"
        if n.get("same"):
            t += "\n(2 induk identik)"
        box(n["x"], n["y"], t, fc, ec, ls, tc=GY if n["cut"] else "black", bold=(n is root))
        for j, k in enumerate(n["kids"]):
            line(n["x"], n["y"], k["x"], k["y"], BL, 1.3, f"induk {j + 1}" if len(n["kids"]) > 1 else "induk")
            draw(k)
    draw(root)
    fig.suptitle(title or "Pohon keturunan jadwal akhir (GA + Hill Climbing)", x=0.01, ha="left", fontsize=11,
                 fontweight="bold")
    fig.text(0.01, 0.006, "Atas = turunan, bawah = leluhur. Cost = 1000 × pelanggaran hard + penalti soft. "
             "Elitisme (salinan identik) diringkas jadi satu kotak.", fontsize=7, color="#555")
    fig.tight_layout(rect=(0, 0.03, 1, 0.96))
    return fig


def run(blok=None, seed=1, depth=3, pop=30, gens=15, kelas=None):
    blok = blok or bloks()[0]
    sessions, rooms, _ = load(blok)
    if kelas:
        sessions = [s for s in sessions if s.kelas == kelas]
    res = solve("GAHC", sessions, rooms, seed=seed, pop_size=pop, generations=gens, track=True)
    t = (f"Pohon keturunan jadwal akhir – Blok {blok}" + (f", kelas {kelas}" if kelas else "") +
         f" (GA {pop} individu × {gens} generasi, lalu HC; seed {seed})")
    return render(res, depth, t), res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--blok", type=int, default=None)
    ap.add_argument("--kelas", default=None, help="mis. 24A (kosong = semua kelas)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--depth", type=int, default=3, help="kedalaman leluhur yang ditampilkan")
    ap.add_argument("--pop", type=int, default=30)
    ap.add_argument("--gens", type=int, default=15)
    ap.add_argument("--semua", action="store_true", help="semua kelas gabungan + 24A-24D, Blok 1 dan 2")
    a = ap.parse_args()
    os.makedirs("output", exist_ok=True)
    jobs = ([(b, k) for b in bloks() for k in [None] + sorted({s.kelas for s in load(b)[0]})] if a.semua
            else [(a.blok or bloks()[0], a.kelas)])
    for b, k in jobs:
        pop, gens = (min(a.pop, 12), min(a.gens, 5)) if (a.semua and k) else (a.pop, a.gens)   # per kelas: masalah kecil
        fig, res = run(b, a.seed, a.depth, pop, gens, k)
        path = f"output/pohon_keturunan_blok{b}_{k or 'semua'}_seed{a.seed}.png"
        fig.savefig(path, dpi=140)
        print(f"Blok {b} {k or 'semua kelas'}: GA cost {res.extra['ga_cost']} -> akhir {res.cost.total}; "
              f"langkah HC {len(res.extra['steps'])} => {path}")
