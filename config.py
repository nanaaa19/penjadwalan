"""Konfigurasi umum: hari, slot waktu, bobot penalti."""
DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat"]
TIMES = ["08.00", "08.50", "09.40", "10.30", "11.20", "12.10",
         "13.00", "13.50", "14.40", "15.30", "16.20"]
ENDS = TIMES[1:] + ["17.10"]
NUM_DAYS, NUM_SLOTS = len(DAYS), len(TIMES)

FRIDAY = 4
FRIDAY_BLOCKED = {4, 5, 6}      # 11.20-13.50 (salat Jumat) -> hard constraint

# Bobot
W_HARD = 1000
W_AFTERNOON = 3     # sesi mulai >= 15.30
W_LUNCH = 4         # sesi 12.10-13.00
W_GAP = 2           # per slot kosong di antara kuliah dalam satu hari
W_OVERLOAD = 3      # per sesi di atas 3 sesi/hari untuk satu kelas
W_FAR_ROOM = 1      # ruang di luar gedung 009
AFTERNOON_START = 9
LUNCH_SLOT = 5
MAX_PER_DAY = 3
HOME_BUILDING = "009"

# Mode "jadwal acuan" (perubahan terbatas): penalti per sesi yang berbeda dari jadwal acuan
W_REF_TIME = 30     # hari/slot berbeda
W_REF_ROOM = 15     # ruang berbeda
