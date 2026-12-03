"""Backend web (Flask). Jalankan: python app.py lalu buka http://127.0.0.1:5000
GET  /               -> halaman web
POST /api/generate   -> {"blok":1,"metode":"GAHC","seed":1,"generations":150,...}"""
import io
from flask import Flask, Response, jsonify, render_template, request
import config as C
from data_loader import HAS_FINAL, bloks, load
from fitness import conflicts, evaluate, kesamaan, perbedaan, reference
from solver import solve, DEFAULTS

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html", defaults=DEFAULTS, bloks=bloks(), has_final=HAS_FINAL)


@app.get("/pohon.png")
def pohon():
    """Gambar pohon pencarian Simple Hill Climbing. Query: blok, kelas, seed, levels."""
    import hc_tree
    a = request.args
    sd = a.get("seed", "126")
    fig, *_ = hc_tree.build(int(a["blok"]) if a.get("blok") else None, a.get("kelas", "24B"), sd if sd == "auto" else int(sd),
                            int(a.get("levels", 6)))
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110)
    import matplotlib.pyplot as plt
    plt.close(fig)
    return Response(buf.getvalue(), mimetype="image/png")


@app.get("/turunan.png")
def turunan():
    """Pohon keturunan jadwal akhir (GA + HC). Query: blok, seed, depth, pop, gens."""
    import lineage_tree
    import matplotlib.pyplot as plt
    a = request.args
    fig, _ = lineage_tree.run(int(a["blok"]) if a.get("blok") else None, int(a.get("seed", 1)), int(a.get("depth", 3)),
                              int(a.get("pop", 30)), int(a.get("gens", 15)), a.get("kelas") or None)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100)
    plt.close(fig)
    return Response(buf.getvalue(), mimetype="image/png")


@app.post("/api/generate")
def generate():
    q = request.get_json(force=True)
    sessions, rooms, base = load(int(q["blok"]) if q.get("blok") else None)
    kw = {k: float(q[k]) if k in ("crossover_rate", "mutation_rate") else int(q[k])
          for k in DEFAULTS if k in q and q[k] != ""}
    acuan = HAS_FINAL and bool(q.get("acuan", True))
    r = solve(q.get("metode", "GAHC"), sessions, rooms, seed=int(q.get("seed", 1)),
              ref=base if acuan else None, **kw)
    p = evaluate(r.chrom, sessions, rooms)       # Cost(x): cost murni (tanpa penalti perubahan)
    b = evaluate(base, sessions, rooms)
    if acuan:                                    # F(x) = Cost(x) + R(x), objektif yang dioptimasi pada mode acuan
        with reference(base):
            objektif = evaluate(r.chrom, sessions, rooms).total
    else:
        objektif = p.total
    return jsonify(
        has_final=HAS_FINAL, cost=p.total, hard=p.hard, soft=p.soft, fitness=p.fitness, acuan=acuan,
        penalti_perubahan=objektif - p.total, objektif=objektif,
        seconds=round(r.seconds, 2), iterations=r.iterations, history=r.history,
        baseline=dict(cost=b.total, hard=b.hard, soft=b.soft),
        kesamaan=kesamaan(r.chrom, base), perbedaan=perbedaan(r.chrom, base, sessions, rooms),
        konflik=conflicts(r.chrom, sessions, rooms),
        jadwal=[dict(kelas=s.kelas, mk=s.mk, dosen="&".join(s.dosen), hari=g[0], slot=g[1],
                     jam=f"{C.TIMES[g[1]]}-{C.ENDS[g[1]]}", ruang=rooms[g[2]])
                for s, g in zip(sessions, r.chrom)])


if __name__ == "__main__":
    app.run(debug=True)
