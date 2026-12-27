from datetime import date, timedelta, datetime, timezone

DAYS = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']
DAY_NAMES = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']

def now_moscow():
    return datetime.now(timezone(timedelta(hours=3)))

class Schedule:
    def __init__(self, repository):
        self.repository = repository
    def parity(self, day):
        start, _ = self.repository.semester
        monday = start - timedelta(days=start.weekday())
        return 'odd' if ((day - monday).days // 7) % 2 == 0 else 'even'

    def day(self, group, weekday, week):
        if week not in ('even', 'odd') or not 0 <= weekday <= 6:
            raise ValueError('Укажите день и чётность недели (even/odd)')
        return self.repository.lessons(group, week, weekday)

    def for_date(self, group, day):
        start, end = self.repository.semester
        if not start <= day <= end:
            return []
        weekday = day.weekday()
        week = self.parity(day)
        return self.day(group, weekday, week)

    def tomorrow(self, group, now):
        day = now.date() + timedelta(days=1)
        if day.weekday() == 6:
            day += timedelta(days=1)
        return day, self.for_date(group, day)

    def nearest(self, group, now):
        for offset in range(15):
            day = now.date() + timedelta(days=offset)
            for lesson in self.for_date(group, day):
                if offset or lesson.start_time >= now.time():
                    return day, lesson
        return None

    @staticmethod
    def format_day(weekday, lessons):
        return DAYS[weekday] + ':\n' + ('\n\n'.join(map(str, lessons)) or 'Занятий нет')
