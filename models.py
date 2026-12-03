from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class Session:
    kelas: str
    mk: str
    dosen: tuple          # dosen kolaborasi dipecah, mis. ("HSY", "SRW")
    hari: int = -1        # jadwal acuan, -1 jika tidak ada
    slot: int = -1
    ruang: str = ""


@dataclass
class Cost:
    hard: int
    soft: int

    @property
    def total(self):
        from config import W_HARD
        return self.hard * W_HARD + self.soft

    @property
    def fitness(self):
        return 1.0 / (1.0 + self.total)


@dataclass
class Result:
    chrom: list
    cost: Cost
    history: List[int] = field(default_factory=list)
    seconds: float = 0.0
    iterations: int = 0     # iterasi HC yang benar-benar dipakai
    extra: dict = field(default_factory=dict)   # silsilah GA / langkah HC (untuk visualisasi)
