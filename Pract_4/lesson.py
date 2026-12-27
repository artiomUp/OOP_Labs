from dataclasses import dataclass
from datetime import time


@dataclass(frozen=True)
class Lesson:
    day: int
    week: str
    start: str
    end: str
    subject: str
    room: str
    teacher: str = ''
    kind: str = ''
    form: str = 'standard'
    comment: str = ''
    url: str = ''
    second_teacher: str = ''

    @property
    def start_time(self):
        return time.fromisoformat(self.start)

    def __str__(self):
        lines = [f'{self.start}–{self.end} | {self.subject}' + (f' ({self.kind})' if self.kind else '')]
        details = []
        if self.room:
            details.append('ауд. ' + self.room)
        if self.form != 'standard':
            details.append({'distant': 'Дистанционно', 'online': 'Онлайн'}.get(self.form, self.form))
        if details:
            lines.append(' · '.join(details))
        if self.teacher or self.second_teacher:
            lines.append(', '.join(t for t in (self.teacher, self.second_teacher) if t))
        if self.comment:
            lines.append(self.comment.strip())
        if self.url:
            lines.append(self.url)
        return '\n'.join(lines)
