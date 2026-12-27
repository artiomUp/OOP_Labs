from dataclasses import dataclass
from sys import intern

MAX_LEVEL = 5

@dataclass(frozen=True, slots=True)
class Address:
    city: str
    street: str
    house: int
    floor: int

    @classmethod
    def from_fields(cls, city: str, street: str, house: str, floor: str):
        city, street = city.strip(), street.strip()
        house, floor = int(house), int(floor)
        if not city or not street or house <= 0 or not 1 <= floor <= MAX_LEVEL:
            raise ValueError('Некорректная запись адреса')
        return cls(intern(city), intern(street), house, floor)
