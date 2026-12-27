from dataclasses import dataclass
from datetime import timedelta
from schedule import DAYS, now_moscow
from repository import ScheduleDataError


@dataclass(frozen=True)
class Screen:
    text: str
    rows: tuple


BACK = ((('Главное меню', 'home'),),)
WEEKS = (('Текущая', 'current'), ('Чётная', 'even'), ('Нечётная', 'odd'))


def grid(buttons, n=2):
    return tuple(tuple(buttons[i:i+n]) for i in range(0, len(buttons), n))


class MenuHandler:
    def __init__(self, repository, schedule):
        self.repository = repository
        self.schedule = schedule

    def home(self, user):
        return self.handle(user, 'home')

    def handle(self, user, data, now=None):
        try:
            return self._handle(user, data, now or now_moscow())
        except ScheduleDataError as exc:
            return Screen(f'{exc}. Проверьте папку data.', BACK)
        except (ValueError, IndexError, KeyError, TypeError) as exc:
            return Screen('Ошибка: ' + str(exc), BACK)
        except OSError:
            return Screen('Не удалось сохранить данные.', BACK)

    def faculties(self):
        buttons = [(f['title'], f"faculty:{f['id']}") for f in self.repository.faculties]
        return Screen('Выберите факультет или подразделение:', grid(buttons) + BACK)

    def week_menu(self, day=None):
        prefix = 'all' if day is None else f'day:{day}'
        return Screen('Выберите неделю:', grid([(label, f'{prefix}:{value}') for label, value in WEEKS], 1) + BACK)

    def _handle(self, user, data, now):
        group = self.repository.get_group(user)
        if data == 'home':
            if group not in self.repository.groups:
                return self.faculties()
            return Screen(f'Расписание ЛЭТИ\nВыбрана группа: {group}\nЧто показать?', (
                (('Сегодня', 'today'), ('Завтра', 'tomorrow')),
                (('Ближайшая пара', 'near_lesson'),),
                (('Выбрать день', 'days'), ('Вся неделя', 'week')),
                (('Сменить группу', 'groups'), ('Помощь', 'help')),
            ))
        if data == 'groups':
            return self.faculties()
        parts = data.split(':')
        if parts[0] == 'faculty' and len(parts) == 2:
            fid = int(parts[1])
            courses = self.repository.courses(fid)
            if not courses:
                raise ValueError('Нет доступных курсов')
            return Screen('Выберите курс:', grid([(f'{c} курс', f'course:{fid}:{c}:0') for c in courses]) + ((('Назад', 'groups'),),) + BACK)
        if parts[0] == 'course' and len(parts) == 4:
            fid, course, page = map(int, parts[1:])
            groups = self.repository.faculty_groups(fid, course)
            if not groups or not 0 <= page < (len(groups)+17)//18:
                raise ValueError('Страница не найдена')
            rows = grid([(g, 'group:'+g) for g in groups[page*18:(page+1)*18]], 3)
            nav = []
            if page:
                nav.append(('←', f'course:{fid}:{course}:{page-1}'))
            if (page+1)*18 < len(groups):
                nav.append(('→', f'course:{fid}:{course}:{page+1}'))
            return Screen(f'Выберите группу ({page+1}/{(len(groups)+17)//18}):', rows + ((tuple(nav),) if nav else ()) + ((('Назад', f'faculty:{fid}'),),) + BACK)
        if parts[0] == 'group' and len(parts) == 2:
            self.repository.set_group(user, parts[1])
            return self._handle(user, 'home', now)
        if group not in self.repository.groups:
            return self.faculties()
        header = f'Группа {group}\n'
        if data == 'help':
            return Screen('Данные из локального снимка расписания ЛЭТИ за осенний семестр 2026–2027. Автоматического обновления нет. Время московское. «Завтра» пропускает воскресенье. Показывается базовое расписание без учёта временных замен. Сессия и каникулы отдельно не учитываются.', BACK)
        if data == 'days':
            return Screen('Выберите день:', grid([(label, f'choose_day:{i}') for i, label in enumerate(DAYS)]) + BACK)
        if parts[0] == 'choose_day' and len(parts) == 2:
            day = int(parts[1])
            if not 0 <= day <= 6:
                raise ValueError('День не найден')
            return self.week_menu(day)
        if data == 'week':
            return self.week_menu()
        if data == 'near_lesson':
            result = self.schedule.nearest(group, now)
            return Screen(header + (f'{result[0]:%d.%m}\n{result[1]}' if result else 'Ближайших занятий не найдено'), BACK)
        if data in ('today', 'tomorrow'):
            day, lessons = self.schedule.tomorrow(group, now) if data == 'tomorrow' else (now.date(), self.schedule.for_date(group, now.date()))
            return Screen(header + f'{day:%d.%m}\n' + self.schedule.format_day(day.weekday(), lessons), BACK)
        if (len(parts) == 2 and parts[0] == 'all') or (len(parts) == 3 and parts[0] == 'day'):
            week = parts[-1]
            if week not in ('current', 'even', 'odd'):
                raise ValueError('Некорректная неделя')
            days = range(7) if parts[0] == 'all' else [int(parts[1])]
            if any(not 0 <= i <= 6 for i in days):
                raise ValueError('День не найден')
            monday = now.date() - timedelta(days=now.weekday())
            label = self.schedule.parity(now.date()) if week == 'current' else week
            blocks = []
            for i in days:
                day = monday + timedelta(days=i)
                lessons = self.schedule.for_date(group, day) if week == 'current' else self.schedule.day(group, i, week)
                blocks.append((f'{day:%d.%m} — ' if week == 'current' else '') + self.schedule.format_day(i, lessons))
            return Screen(header + ('Чётная' if label == 'even' else 'Нечётная') + ' неделя\n\n' + '\n\n'.join(blocks), BACK)
        return Screen('Эта кнопка не распознана.', BACK)
