from utils import by_id


def menu(title, actions, heading=None):
    running=True
    while running:
        print(f'\n===== {title} =====')
        if heading: heading()
        options=actions() if callable(actions) else actions
        for key,(label,_) in options.items(): print(f'{key}. {label}')
        print('0. Назад')
        choice=input('Выберите действие: ').strip()
        try:
            if choice=='0': running=False
            elif choice in options: options[choice][1]()
            else: print('Некорректный выбор')
        except ValueError as error: print(f'Ошибка: {error}')



def select_object(objects,id_attr,prompt='Введите ID (0 — назад): '):
    if not objects: print('Список пуст'); return None
    for obj in objects: print(obj)
    value=int(input(prompt))
    return None if value==0 else by_id(objects,id_attr,value)

