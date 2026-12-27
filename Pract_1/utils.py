def normalize_phone(phone):
    phone = ''.join(c for c in phone if c not in ' -()')
    if phone.startswith('+'): phone = phone[1:]
    if not phone.isascii() or not phone.isdigit(): raise ValueError('Некорректный телефон')
    if len(phone)==10: phone='7'+phone
    if len(phone)==11 and phone.startswith('8'): phone='7'+phone[1:]
    if len(phone)!=11 or not phone.startswith('7'): raise ValueError('Некорректный телефон')
    return '+'+phone



def nonempty(value, label):
    if not isinstance(value,str) or not value.strip(): raise ValueError(f'{label}: пустое значение')
    return value.strip()



def update_person(person,people,name=None,surname=None,phone=None):
    name=person.name if name is None else nonempty(name,'Имя')
    surname=person.surname if surname is None else nonempty(surname,'Фамилия')
    phone=person.phone if phone is None else normalize_phone(phone)
    if any(p is not person and p.phone==phone for p in people): raise ValueError('Телефон уже используется')
    person.name=name; person.surname=surname; person.change_phone(phone)
    return person



def by_id(items,attribute,value):
    for item in items:
        if getattr(item,attribute)==value: return item
    raise ValueError('ID не найден')

