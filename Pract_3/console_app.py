import csv
import xml.etree.ElementTree as ET
from pathlib import Path
from time import perf_counter
from parsers import get_parser
from statistics_service import StatisticsService, StatisticsResult


class ConsoleApp:
    def __init__(self, unique_only: bool = True):
        self.service = StatisticsService(unique_only)

    def run(self):
        print('Анализ справочников CSV и XML. Для выхода: exit')
        while True:
            try:
                command = input('\nПуть к файлу: ').strip()
                if command.lower() == 'exit':
                    break
                if not command:
                    continue
                path = Path(command.strip('"')).expanduser()
                start = perf_counter()
                result = self.service.calculate(get_parser(path).parse(path))
                elapsed = perf_counter() - start
                self.show(result, elapsed)
            except (OSError, ValueError, TypeError, csv.Error, ET.ParseError) as error:
                print(f'Ошибка: {error}')
            except (EOFError, KeyboardInterrupt):
                print('\nЗавершение работы.')
                break

    @staticmethod
    def show(result: StatisticsResult, elapsed: float):
        print(f'Всего записей: {result.total}')
        print(f'Уникальных записей: {result.unique}')
        print(f'Групп дубликатов: {len(result.duplicates)}')
        print(f'Лишних повторений: {result.total - result.unique}')
        print('\nДублирующиеся записи:')
        if not result.duplicates:
            print('Нет')
        for address, count in result.duplicates.items():
            print(f'{address.city}; {address.street}; дом {address.house}; '
                  f'{address.floor} эт. — {count} записей')
        print('\nГород                               1 эт.     2 эт.     3 эт.     4 эт.     5 эт.')
        for city, floors in sorted(result.floors_by_city.items()):
            print(f'{city:30}' + ''.join(f'{n:10}' for n in floors))
        print(f'\nВремя чтения и расчёта: {elapsed:.3f} с')
