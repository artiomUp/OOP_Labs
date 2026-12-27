import argparse
import json
from datetime import time
from pathlib import Path


def convert_schedule(source):
    result = {}
    for group, info in source.items():
        weeks = {
            'odd': {str(day): [] for day in range(7)},
            'even': {str(day): [] for day in range(7)},
        }
        for day, details in info['days'].items():
            for row in details['lessons']:
                week = {'1': 'odd', '2': 'even'}[str(row['week'])]
                lesson = {
                    'start': row['start_time'],
                    'end': row['end_time'],
                    'subject': row['name'],
                    'room': row.get('room') or '',
                    'teacher': row.get('teacher') or '',
                    'kind': row.get('subjectType') or '',
                    'form': row.get('form') or 'standard',
                    'comment': row.get('comment') or '',
                    'url': row.get('url') or '',
                    'second_teacher': row.get('second_teacher') or '',
                }
                weeks[week][day].append(lesson)
        for days in weeks.values():
            for lessons in days.values():
                lessons.sort(key=lambda lesson: time.fromisoformat(lesson['start']))
        result[group] = weeks
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Исходный schedule.json или api_result.json')
    parser.add_argument('destination', type=Path, help='Новый JSON с индексами')
    args = parser.parse_args()
    if args.source.resolve() == args.destination.resolve():
        parser.error('Укажите другой выходной файл, чтобы не потерять исходные данные.')
    data = json.loads(args.source.read_text(encoding='utf-8'))
    if 'schedule' in data:
        response = data['schedule']
        if response.get('ok') is not True:
            parser.error('В исходном файле нет успешного ответа с расписанием.')
        data = response['data']
    converted = convert_schedule(data)
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    args.destination.write_text(json.dumps(converted, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'Преобразовано групп: {len(converted)}')


if __name__ == '__main__':
    main()
