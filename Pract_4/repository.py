import json
from pathlib import Path
from datetime import date
from lesson import Lesson


class ScheduleDataError(RuntimeError):
    pass


class Repository:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.data_folder = self.folder / "data"
        self._cache = {}
        self.path = self.folder / 'users.json'
        self.users = json.loads(self.path.read_text(encoding='utf-8')) if self.path.exists() else {}

    def _load(self, name):
        # Читаем каждый локальный файл один раз за запуск программы.
        if name not in self._cache:
            path = self.data_folder / f'{name}.json'
            try:
                data = json.loads(path.read_text(encoding='utf-8'))
            except (OSError, ValueError) as exc:
                raise ScheduleDataError(f'Не удалось прочитать {path.name}') from exc
            if not isinstance(data, list if name == 'groups' else dict):
                raise ScheduleDataError(f'Неверный формат файла {path.name}')
            self._cache[name] = data
        return self._cache[name]

    @property
    def faculties(self):
        return self._load('groups')

    def faculty_groups(self, faculty_id, course=None):
        return sorted({g['number'] for f in self.faculties if f['id'] == faculty_id
                       for d in f['departments'] for g in d['groups']
                       if course is None or g['course'] == course})

    def courses(self, faculty_id):
        return sorted({g['course'] for f in self.faculties if f['id'] == faculty_id
                       for d in f['departments'] for g in d['groups']})

    @property
    def groups(self):
        return sorted({g['number'] for f in self.faculties for d in f['departments'] for g in d['groups']})

    @property
    def semester(self):
        data = self._load('semester')
        return date.fromisoformat(data['startDate'][:10]), date.fromisoformat(data['endDate'][:10])

    def lessons(self, group, week, weekday):
        data = self._load('schedule')
        if group not in data:
            raise ValueError('Расписание группы не найдено.')
        rows = data[group][week][str(weekday)]
        lessons = []
        for row in rows:
            lesson = Lesson(day=weekday, week=week, **row)
            lessons.append(lesson)
        return lessons

    def set_group(self, user, group):
        if group not in self.groups:
            raise ValueError('Группа не найдена.')
        updated = dict(self.users, **{str(user): group})
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(updated), encoding='utf-8')
        tmp.replace(self.path)
        self.users = updated

    def get_group(self, user):
        return self.users.get(str(user))
