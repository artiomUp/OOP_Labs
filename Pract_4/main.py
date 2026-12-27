from pathlib import Path


def load_token(folder: Path) -> str:
    path = folder / 'token.txt'
    try:
        token = path.read_text(encoding='utf-8-sig').strip()
    except FileNotFoundError:
        raise SystemExit('Создайте token.txt рядом с main.py и вставьте токен BotFather.') from None
    except (OSError, UnicodeError):
        raise SystemExit('Не удалось прочитать token.txt. Проверьте файл и его кодировку.') from None
    if not token:
        raise SystemExit('Файл token.txt пуст. Вставьте токен BotFather.')
    return token


if __name__ == '__main__':
    folder = Path(__file__).resolve().parent
    token = load_token(folder)
    from repository import Repository
    from schedule import Schedule
    from bot import Bot

    repo = Repository(folder)
    Bot(token, repo, Schedule(repo)).run()
