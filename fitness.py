"""Fungsi cost/fitness dan laporan konflik.
Kromosom: list gen [hari, slot, idx_ruang], satu gen per sesi."""
from collections import defaultdict
import config as C
from models import Cost


_REF = None


class reference:
    """with reference(jadwal_acuan): ... -> evaluate() menambah penalti untuk tiap sesi yang
    berbeda dari jadwal acuan (perubahan terbatas). reference(None) = nonaktif."""

    def __init__(self, ref):
        self.ref = ref

    def __enter__(self):
        global _REF
        self.old, _REF = _REF, self.ref
        return self

    def __exit__(self, *exc):
        global _REF
        _REF = self.old


def kesamaan(chrom, ref):
    n = len(ref)
    waktu = sum(g[0] == r[0] and g[1] == r[1] for g, r in zip(chrom, ref))
    penuh = sum(g == r for g, r in zip(chrom, ref))
    return dict(n=n, sama_waktu=waktu, sama_lengkap=penuh, waktu=100 * waktu / n, lengkap=100 * penuh / n)


def perbedaan(chrom, ref, sessions, rooms):
    out = []
    for s, g, r in zip(sessions, chrom, ref):
        if g != r:
            out.append(f"{s.mk} ({s.kelas}): {C.DAYS[r[0]]} {C.TIMES[r[1]]} {rooms[r[2]]}  →  "
                       f"{C.DAYS[g[0]]} {C.TIMES[g[1]]} {rooms[g[2]]}")
    return out


def evaluate(chrom, sessions, rooms):
    hard = soft = 0
    dosen_t, room_t, kelas_t = set(), set(), set()
    per_day = defaultdict(list)
    for s, (d, sl, r) in zip(sessions, chrom):
        t = d * C.NUM_SLOTS + sl
        if d == C.FRIDAY and sl in C.FRIDAY_BLOCKED:
            hard += 1
        for o in s.dosen:
            hard += (o, t) in dosen_t
            dosen_t.add((o, t))
        hard += (r, t) in room_t
        room_t.add((r, t))
        hard += (s.kelas, t) in kelas_t
        kelas_t.add((s.kelas, t))
        if sl >= C.AFTERNOON_START:
            soft += C.W_AFTERNOON
        if sl == C.LUNCH_SLOT:
            soft += C.W_LUNCH
        if not rooms[r].startswith(C.HOME_BUILDING):
            soft += C.W_FAR_ROOM
        per_day[(s.kelas, d)].append(sl)
    for slots in per_day.values():
        soft += (max(slots) - min(slots) + 1 - len(set(slots))) * C.W_GAP
        if len(slots) > C.MAX_PER_DAY:
            soft += (len(slots) - C.MAX_PER_DAY) * C.W_OVERLOAD
    if _REF is not None:
        for g, r in zip(chrom, _REF):
            if g[0] != r[0] or g[1] != r[1]:
                soft += C.W_REF_TIME
            if g[2] != r[2]:
                soft += C.W_REF_ROOM
    return Cost(hard, soft)


def conflicts(chrom, sessions, rooms):
    """Daftar teks konflik hard yang masih ada."""
    out, grp = [], defaultdict(list)
    for i, (s, (d, sl, r)) in enumerate(zip(sessions, chrom)):
        t = d * C.NUM_SLOTS + sl
        if d == C.FRIDAY and sl in C.FRIDAY_BLOCKED:
            out.append(f"{s.mk} ({s.kelas}) dijadwalkan saat salat Jumat")
        for o in s.dosen:
            grp[("Dosen " + o, t)].append(i)
        grp[("Ruang " + rooms[r], t)].append(i)
        grp[("Kelas " + s.kelas, t)].append(i)
    for (nama, t), ids in grp.items():
        if len(ids) > 1:
            mk = " & ".join(f"{sessions[i].mk} ({sessions[i].kelas})" for i in ids)
            out.append(f"{nama} bentrok {C.DAYS[t // C.NUM_SLOTS]} "
                       f"{C.TIMES[t % C.NUM_SLOTS]}: {mk}")
    return out
