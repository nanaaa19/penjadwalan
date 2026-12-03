# Penjadwalan Mata Kuliah: GA, Hill Climbing, dan GA + HC

Kode dan data untuk naskah jurnal TeknoIS. Membandingkan Algoritma Genetika (GA), Hill Climbing (HC),
dan gabungan GA + HC pada penjadwalan Blok 2 semester 6 PSIK angkatan 2024 (30 sesi).

## Isi
- `data/jadwal_psik24_sem6.csv` : data sesi dan jadwal acuan (dosen dianonimkan Dosen 1-7).
- `fitness.py`, `genetic_algorithm.py`, `hill_climbing.py`, `solver.py` : fungsi cost dan algoritma.
- `experiment.py` : eksperimen 10 seed (mode murni dan mode acuan). `--plot` membuat Gambar 2.
- `eksperimen_tambahan_1.py`, `eksperimen_tambahan_2.py` : evaluasi per seed, baseline, variasi jadwal acuan, sensitivitas bobot.
- `app.py`, `templates/` : aplikasi web Flask.
- `hasil/` : keluaran eksperimen yang dilaporkan di naskah (waktu bergantung perangkat).

## Menjalankan
```
pip install -r requirements.txt
python experiment.py --blok 2 --runs 10 --plot   # hasil di folder output/
python app.py                                    # aplikasi web
```
Mode acuan aktif bila `ADA_JADWAL_ACUAN = True` di `data_loader.py` (atau variabel lingkungan `JADWAL_ACUAN=1`).
