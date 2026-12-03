"""Memuat dataset sesi kuliah dari CSV. Mendukung dua format kolom:
  A) blok,kelas,mk,dosen,hari,slot,ruang           (hari/slot berupa angka)
  B) Angkatan,Mata Kuliah,Jam,Dosen,Ruangan,Kelas,Hari,Prodi,Blok   (hari/jam berupa teks, mis. SENIN, 08.00-08.50)
Ganti file yang dipakai: ubah DATA_FILE di bawah, atau set environment variable JADWAL_CSV."""
import csv
import os
import re
import config as C
from models import Session

DATA_FILE = "jadwal_psik24_sem6.csv"   # <- data semester 6 (ganti ke "jadwal_psik24.csv" untuk data semester ganjil)
# True  = isi CSV diperlakukan sebagai JADWAL ACUAN: dipakai sebagai pembanding dan untuk mode acuan
#         (perubahan terbatas; antarmuka menampilkan kotak centang mode acuan).
# False = hanya mode murni; hasil dibandingkan dengan jadwal di CSV tanpa penalti perubahan.
# Bisa diganti tanpa mengubah kode lewat environment variable JADWAL_ACUAN=1 / 0
# (nama lama JADWAL_FINAL tetap dikenali).
ADA_JADWAL_ACUAN = True
_env = os.environ.get("JADWAL_ACUAN", os.environ.get("JADWAL_FINAL"))
HAS_ACUAN = {"0": False, "1": True}.get(_env, ADA_JADWAL_ACUAN)
HAS_FINAL = HAS_ACUAN                  # alias nama lama agar modul lain tetap berjalan
PATH = os.environ.get("JADWAL_CSV") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", DATA_FILE)

_ALIAS = {"blok": ("blok",), "kelas": ("kelas",), "mk": ("mk", "mata kuliah", "matakuliah"),
          "dosen": ("dosen",), "hari": ("hari",), "slot": ("slot", "jam"), "ruang": ("ruang", "ruangan")}
_HARI = {"SENIN": 0, "SELASA": 1, "RABU": 2, "KAMIS": 3, "JUMAT": 4}


def _pick(row, key, path):
    for a in _ALIAS[key]:
        if a in row and str(row[a]).strip() != "":
            return str(row[a]).strip()
    raise ValueError(f"Kolom '{_ALIAS[key][0]}' tidak ditemukan/kosong di {path}. "
                     f"Kolom yang ada: {list(row.keys())}")


def _hari(v):
    s = v.upper().replace("’", "'").replace("JUM'AT", "JUMAT")
    if s.isdigit():
        return int(s)
    if s not in _HARI:
        raise ValueError(f"Nama hari '{v}' tidak dikenali (pakai SENIN..JUMAT).")
    return _HARI[s]


def _slot(v):
    if v.isdigit() and len(v) <= 2:                       # sudah berupa nomor slot
        return int(v)
    start = v.replace(",", ".").replace(":", ".").split("-")[0].strip()
    h, _, m = start.partition(".")
    start = f"{int(h):02d}.{m or '00'}"
    if start not in C.TIMES:
        raise ValueError(f"Jam mulai '{start}' tidak ada di config.TIMES {C.TIMES}. "
                         f"Tambahkan slotnya di config.py (TIMES dan ENDS) bila memang dipakai.")
    return C.TIMES.index(start)


def _read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:      # utf-8-sig: buang BOM dari Excel
        rd = csv.DictReader(f)
        rows = [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items()} for r in rd]
    if not rows:
        raise ValueError(f"File {path} kosong.")
    out = []
    for r in rows:
        out.append(dict(
            blok=int(re.search(r"\d+", _pick(r, "blok", path)).group()),
            kelas=_pick(r, "kelas", path),
            mk=re.sub(r"\s+", " ", _pick(r, "mk", path)),
            dosen=[d.strip() for d in _pick(r, "dosen", path).split("&")],
            hari=_hari(_pick(r, "hari", path)),
            slot=_slot(_pick(r, "slot", path)),
            ruang=_pick(r, "ruang", path)))
    return out


def bloks(path=PATH):
    """Daftar blok yang ada di file."""
    return sorted({r["blok"] for r in _read(path)})


def load(blok=None, path=PATH):
    """Return (sessions, rooms, baseline_chromosome). blok=None -> blok pertama yang ada di file."""
    rows = _read(path)
    ada = sorted({r["blok"] for r in rows})
    if blok is None:
        blok = ada[0]
    if blok not in ada:
        raise ValueError(f"Blok {blok} tidak ada di {os.path.basename(path)}. Blok yang tersedia: {ada}. "
                         f"Jalankan dengan --blok {ada[0]}.")
    rooms = sorted({r["ruang"] for r in rows})
    sel = [r for r in rows if r["blok"] == blok]
    sessions = [Session(r["kelas"], r["mk"], tuple(r["dosen"]), r["hari"], r["slot"], r["ruang"]) for r in sel]
    baseline = [[s.hari, s.slot, rooms.index(s.ruang)] for s in sessions]
    return sessions, rooms, baseline
