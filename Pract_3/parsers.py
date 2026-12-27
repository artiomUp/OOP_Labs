import csv
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterator
from address import Address


class AddressParser(ABC):
    @abstractmethod
    def parse(self, path: Path) -> Iterator[Address]:
        pass


class CsvParser(AddressParser):
    def parse(self, path: Path) -> Iterator[Address]:
        with path.open(encoding='utf-8-sig', newline='') as file:
            reader = csv.DictReader(file, delimiter=';', strict=True)
            if reader.fieldnames != ['city', 'street', 'house', 'floor']:
                raise ValueError('Неверный заголовок CSV')
            for row in reader:
                try:
                    if None in row or any(v is None for v in row.values()):
                        raise ValueError('Неверное число полей')
                    yield Address.from_fields(**row)
                except (ValueError, TypeError) as error:
                    raise ValueError(f'CSV, строка {reader.line_num}: {error}') from error


class XmlParser(AddressParser):
    def parse(self, path: Path) -> Iterator[Address]:
        with path.open('rb') as file:
            stack = []
            for event, element in ET.iterparse(file, events=('start', 'end')):
                if event == 'start':
                    stack.append(element)
                    if len(stack) == 1 and element.tag != 'root':
                        raise ValueError('Ожидается корневой тег root')
                    if len(stack) > 2 or (len(stack) == 2 and element.tag != 'item'):
                        raise ValueError('Неверная структура XML')
                else:
                    if len(stack) == 2:
                        address = Address.from_fields(**element.attrib)
                        stack[0].remove(element)
                        element.clear()
                        yield address
                    stack.pop()


def get_parser(path: Path) -> AddressParser:
    parsers = {'.csv': CsvParser, '.xml': XmlParser}
    parser = parsers.get(path.suffix.lower())
    if parser is None:
        raise ValueError('Поддерживаются только CSV и XML')
    return parser()
