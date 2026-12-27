import tempfile
import unittest
from pathlib import Path
from address import Address
from parsers import CsvParser, XmlParser, get_parser
from statistics_service import StatisticsService


class TestApplication(unittest.TestCase):
    def setUp(self):
        self.a = Address('Барнаул', 'Дальняя улица', 56, 2)
        self.b = Address('Братск', 'Улица, тест', 65, 5)

    def test_statistics(self):
        result = StatisticsService().calculate([self.a, self.a, self.b])
        self.assertEqual((result.total, result.unique), (3, 2))
        self.assertEqual(result.duplicates, {self.a: 2})
        self.assertEqual(result.floors_by_city['Барнаул'], [0, 1, 0, 0, 0])

    def test_all_records(self):
        result = StatisticsService(False).calculate([self.a, self.a])
        self.assertEqual(result.floors_by_city['Барнаул'][1], 2)

    def test_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'test.csv'
            path.write_text('city;street;house;floor\nБарнаул;Дальняя улица;56;2\n'
                            'Братск;"Улица, тест";65;5\n', encoding='utf-8')
            self.assertEqual(list(CsvParser().parse(path)), [self.a, self.b])

    def test_xml(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'test.xml'
            path.write_text('<root><item city="Барнаул" street="Дальняя улица" '
                            'house="56" floor="2" /></root>', encoding='utf-8')
            self.assertEqual(list(XmlParser().parse(path)), [self.a])

    def test_invalid_floor(self):
        with self.assertRaises(ValueError):
            Address.from_fields('Город', 'Улица', '1', '6')

    def test_unknown_extension(self):
        with self.assertRaises(ValueError):
            get_parser(Path('test.txt'))

    def test_empty(self):
        self.assertEqual(StatisticsService().calculate([]).total, 0)


if __name__ == '__main__':
    unittest.main(verbosity=2, exit=False)
    input("\nНажмите Enter для завершения...")
