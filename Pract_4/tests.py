import json
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from datetime import datetime, date
from convert_schedule import convert_schedule
from repository import Repository, ScheduleDataError
from schedule import Schedule
from menu import MenuHandler
from main import load_token


class TokenTests(unittest.TestCase):
    def test_token_file(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / 'token.txt').write_text('  123:example\n', encoding='utf-8-sig')
            self.assertEqual(load_token(folder), '123:example')

    def test_missing_token(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                load_token(Path(tmp))

    def test_empty_token(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / 'token.txt').write_text('  \n', encoding='utf-8')
            with self.assertRaises(SystemExit):
                load_token(folder)


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = tmp.name
        data = json.loads(Path(__file__).with_name('test_fixture.json').read_text(encoding='utf-8'))
        data_folder = Path(tmp.name) / 'data'
        data_folder.mkdir()
        for name, value in data.items():
            (data_folder / f'{name}.json').write_text(json.dumps(value), encoding='utf-8')
        self.repo = Repository(tmp.name)
        self.schedule = Schedule(self.repo)
        self.menu = MenuHandler(self.repo, self.schedule)

    def test_parity(self):
        self.assertEqual(self.schedule.parity(date(2026,9,1)), 'odd')
        self.assertEqual(self.schedule.parity(date(2026,9,7)), 'even')

    def test_group(self):
        self.assertIn('5351', self.repo.groups)
        self.repo.set_group(1, '5351')
        self.assertEqual(Repository(self.folder).get_group(1), '5351')
        self.assertIsNone(self.repo.get_group(2))

    def test_invalid_group(self):
        with self.assertRaises(ValueError):
            self.repo.set_group(1, '9999')

    def test_day(self):
        odd = self.schedule.day('5351',0,'odd')
        even = self.schedule.day('5351',0,'even')
        self.assertEqual(len(odd),4)
        self.assertEqual(len(even),4)
        self.assertEqual(odd[2].kind,'Пр')
        self.assertEqual(even[2].kind,'Лаб')
        self.assertEqual(even[2].room,'1154')

    def test_tomorrow(self):
        day, lessons = self.schedule.tomorrow('5351', datetime(2026,9,5))
        self.assertEqual(day,date(2026,9,7))
        self.assertEqual(lessons[2].kind,'Лаб')

    def test_nearest(self):
        day, lesson = self.schedule.nearest('5351', datetime(2026,9,7,12))
        self.assertEqual(day,date(2026,9,7))
        self.assertEqual(lesson.subject,'Физкультура')

    def test_outside_semester(self):
        self.assertEqual(self.schedule.for_date('5351',date(2026,8,31)),[])
        self.assertIsNone(self.schedule.nearest('5351',datetime(2027,2,8)))

    def test_base_schedule(self):
        source = {'5351': {'days': {'0': {'lessons': [{
            'week': 1, 'start_time': '08:00', 'end_time': '09:30',
            'name': 'Предмет', 'room': '100', 'teacher': 'Преподаватель',
            'temp_changes': [{'type': 'room', 'room': '200'}],
        }]}}}}
        row = convert_schedule(source)['5351']['odd']['0'][0]
        self.assertEqual(row['room'], '100')
        self.assertNotIn('changes', row)
        self.assertEqual(self.schedule.for_date('5351', date(2026,9,14)),
                         self.schedule.day('5351', 0, 'odd'))

    def test_cache(self):
        groups = self.repo.groups
        (Path(self.folder) / 'data' / 'groups.json').unlink()
        self.assertEqual(self.repo.groups, groups)
        with self.assertRaises(ScheduleDataError):
            Repository(self.folder).groups

    def test_buttons(self):
        self.assertIn(('ФКТИ','faculty:3'), self.menu.home(1).rows[0])
        self.assertIn(('2 курс','course:3:2:0'), self.menu.handle(1,'faculty:3').rows[0])
        self.assertIn(('5351','group:5351'), self.menu.handle(1,'course:3:2:0').rows[0])
        self.assertIn('5351',self.menu.handle(1,'group:5351').text)
        self.assertIn('Низкоуровневое программирование',self.menu.handle(1,'day:0:even').text)
        self.assertIn('Лаб',self.menu.handle(1,'today',datetime(2026,9,7)).text)
        self.assertIn('Чётная',self.menu.handle(1,'all:current',datetime(2026,9,7)).text)

    def test_missing_data(self):
        (Path(self.folder) / 'data' / 'groups.json').unlink()
        self.assertIn('Не удалось', self.menu.home(1).text)

    def test_invalid_json(self):
        (Path(self.folder) / 'data' / 'groups.json').write_text('invalid', encoding='utf-8')
        with self.assertRaises(ScheduleDataError):
            self.repo.groups

    def test_bad_button(self):
        self.menu.handle(1,'group:5351')
        self.assertIn('Ошибка',self.menu.handle(1,'day:-1:even').text)
        self.assertIn('не распознана',self.menu.handle(1,'bad').text)


class RealDataTests(unittest.TestCase):
    def test_full_snapshot(self):
        repo = Repository(Path(__file__).resolve().parent)
        data = repo._load('schedule')
        self.assertEqual(len(data), 617)
        count = 0
        for group in data:
            for week in ('odd', 'even'):
                self.assertEqual(set(data[group][week]), set(map(str, range(7))))
                for weekday in range(7):
                    lessons = repo.lessons(group, week, weekday)
                    self.assertEqual(lessons, sorted(lessons, key=lambda lesson: lesson.start_time))
                    self.assertTrue(all(lesson.day == weekday and lesson.week == week for lesson in lessons))
                    count += len(lessons)
        self.assertEqual(count, 22041)
        self.assertIn('5351', repo.groups)
        self.assertEqual(repo.semester, (date(2026,9,1), date(2027,2,7)))


if __name__ == '__main__':
    unittest.main(verbosity=2)
