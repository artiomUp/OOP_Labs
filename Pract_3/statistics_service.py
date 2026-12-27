from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Iterable
from address import Address, MAX_LEVEL


@dataclass
class StatisticsResult:
    total: int
    unique: int
    duplicates: dict[Address, int]
    floors_by_city: dict[str, list[int]]


class StatisticsService:
    def __init__(self, unique_only: bool = True):
        self.unique_only = unique_only

    def calculate(self, addresses: Iterable[Address]) -> StatisticsResult:
        counts = Counter(addresses)
        floors = defaultdict(lambda: [0] * MAX_LEVEL)
        duplicates = {}
        total = 0
        for address, count in counts.items():
            total += count
            if count > 1:
                duplicates[address] = count
            floors[address.city][address.floor - 1] += 1 if self.unique_only else count
        return StatisticsResult(total, len(counts), duplicates, dict(floors))
