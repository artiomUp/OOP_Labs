from copy import deepcopy
from math import isfinite
from utils import normalize_phone, nonempty, by_id
from delivery import DeliveryMethod


ORDER_STATUSES = {0:'Создан',1:'Подтверждён',2:'В доставке',3:'Готов к выдаче',4:'Завершён',5:'Отменён'}



class Person:
    def __init__(self,name,surname,phone):
        self.name=nonempty(name,'Имя'); self.surname=nonempty(surname,'Фамилия')
        self.__phone=normalize_phone(phone)
    @property
    def phone(self): return self.__phone
    def change_phone(self,phone): self.__phone=normalize_phone(phone)
    def __str__(self): return f'{self.surname} {self.name}, {self.phone}'



class Customer(Person):
    def __init__(self,customer_id,name,surname,phone):
        super().__init__(name,surname,phone); self.customer_id=customer_id; self.__orders=[]
    @property
    def orders(self): return self.__orders.copy()
    def add_order(self,order_id):
        if order_id in self.__orders: raise ValueError('Заказ уже добавлен')
        self.__orders.append(order_id)
    def __str__(self): return f'ID: {self.customer_id} | {super().__str__()}'



class Courier(Person):
    def __init__(self,courier_id,name,surname,phone,is_express=False):
        super().__init__(name,surname,phone); self.courier_id=courier_id; self.__orders=[]; self.set_express(is_express)
    @property
    def is_express(self): return self.__is_express
    def set_express(self,value):
        if type(value) is not bool: raise ValueError('Некорректный тип курьера')
        if self.__orders and value != self.__is_express: raise ValueError('У курьера есть активные заказы')
        self.__is_express=value
    @property
    def orders(self): return self.__orders.copy()
    @property
    def max_orders(self): return 3 if self.is_express else 2
    @property
    def free_slots(self): return self.max_orders-len(self.__orders)
    @property
    def is_available(self): return self.free_slots>0
    def add_order(self,order_id):
        if order_id in self.__orders or not self.is_available: raise ValueError('Курьер недоступен или заказ уже назначен')
        self.__orders.append(order_id)
    def remove_order(self,order_id):
        if order_id not in self.__orders: raise ValueError('Заказ не назначен курьеру')
        self.__orders.remove(order_id)
    def __str__(self): return f'ID: {self.courier_id} | {super().__str__()} | '+('Экспресс' if self.is_express else 'Обычный')



class Product:
    def __init__(self,product_id,name,price):
        self.product_id=product_id; self.name=nonempty(name,'Название')
        if isinstance(price,bool) or not isinstance(price,(int,float)) or not isfinite(price) or price<0: raise ValueError('Некорректная цена')
        self.price=price
    def __str__(self): return f'{self.product_id}. {self.name}: {self.price:.2f} руб.'



class PickupPoint:
    def __init__(self,pickup_id,address,working_hours):
        self.pickup_id=pickup_id; self.address=nonempty(address,'Адрес'); self.working_hours=nonempty(working_hours,'Часы работы')
    def __str__(self): return f'{self.pickup_id}. {self.address} ({self.working_hours})'



class OrderItem:
    def __init__(self,product,quantity):
        self.product_id=product.product_id; self.name=product.name; self.price=product.price; self.set_quantity(quantity)
    @staticmethod
    def validate_quantity(quantity):
        if type(quantity) is not int or quantity<=0: raise ValueError('Количество должно быть целым положительным числом')
    def set_quantity(self,quantity): self.validate_quantity(quantity); self.quantity=quantity
    def add_quantity(self,quantity): self.validate_quantity(quantity); self.quantity+=quantity
    @property
    def total_cost(self): return self.price*self.quantity
    def __str__(self): return f'{self.product_id}. {self.name} — {self.quantity} шт., {self.total_cost:.2f} руб.'



class Order:
    def __init__(self,order_id,customer,address=None):
        self.order_id=order_id; self.customer=customer; self.__address=address; self.__items=[]; self.__status=0; self.__delivery_method=None; self.__courier=None; self.__pickup_point=None; self.__delivery_cost=0
    @property
    def address(self): return self.__address
    @property
    def items(self): return deepcopy(self.__items)
    @property
    def items_cost(self): return sum(item.total_cost for item in self.__items)
    @property
    def delivery_cost(self): return self.__delivery_cost
    @property
    def total_cost(self): return self.items_cost+self.delivery_cost
    @property
    def status(self): return self.__status
    @property
    def courier(self): return self.__courier
    @property
    def pickup_point(self): return deepcopy(self.__pickup_point)
    @property
    def delivery_method(self): return self.__delivery_method
    def __check_editable(self):
        if self.status!=0: raise ValueError('Заказ больше нельзя редактировать')
    def add_item(self,product,quantity):
        self.__check_editable(); OrderItem.validate_quantity(quantity)
        for item in self.__items:
            if item.product_id==product.product_id: item.add_quantity(quantity); return
        self.__items.append(OrderItem(product,quantity))
    def update_item_quantity(self,product_id,quantity): self.__check_editable(); by_id(self.__items,'product_id',product_id).set_quantity(quantity)
    def remove_item(self,product_id): self.__check_editable(); self.__items.remove(by_id(self.__items,'product_id',product_id))
    def set_address(self,address):
        self.__check_editable()
        if self.__pickup_point is not None: raise ValueError('Измените пункт самовывоза')
        self.__address=nonempty(address,'Адрес')
    def set_delivery(self,method,address=None,pickup_point=None):
        self.__check_editable()
        if not isinstance(method,DeliveryMethod): raise ValueError('Некорректный способ доставки')
        if method.requires_courier(): new_address=nonempty(address,'Адрес'); point=None
        else:
            if not isinstance(pickup_point,PickupPoint): raise ValueError('ПВЗ не выбран')
            point=deepcopy(pickup_point); new_address=point.address
        cost=method.calculate_cost(); self.__address=new_address; self.__pickup_point=point; self.__delivery_method=method; self.__delivery_cost=cost
    def get_available_statuses(self):
        if self.status==0: return [1,5]
        if self.status==1:
            if self.delivery_method.requires_courier(): return [2,5] if self.courier else [5]
            return [3,5]
        if self.status==2: return [4]
        if self.status==3: return [4,5]
        return []
    def change_status(self,status):
        if type(status) is not int or status not in self.get_available_statuses(): raise ValueError('Недопустимое изменение статуса')
        if status==1:
            if not self.__items: raise ValueError('Заказ пуст')
            if self.delivery_method is None or not self.address: raise ValueError('Доставка не выбрана')
        self.__status=status
    def assign_courier(self,courier):
        if self.status not in (1,2) or not self.delivery_method.accepts_courier(courier): raise ValueError('Нельзя назначить этого курьера')
        if self.courier is courier: return
        courier.add_order(self.order_id)
        if self.courier is not None: self.courier.remove_order(self.order_id)
        self.__courier=courier
    def release_courier(self):
        if self.status not in (4,5): raise ValueError('Заказ ещё активен')
        if self.courier and self.order_id in self.courier.orders: self.courier.remove_order(self.order_id)
    def __str__(self):
        lines=[f'Заказ №{self.order_id}',f'Покупатель: {self.customer}',f'Статус: {ORDER_STATUSES[self.status]}','Товары:']
        lines += [str(i) for i in self.__items] or ['Заказ пуст']
        lines.append(f'Стоимость товаров: {self.items_cost:.2f} руб.')
        if self.delivery_method:
            lines += [f'Доставка: {self.delivery_method}',f'Срок: {self.delivery_method.calculate_time()}',f'Адрес: {self.address}']
            if self.__pickup_point: lines.append(f'Часы работы: {self.__pickup_point.working_hours}')
            elif self.courier: lines.append(f'Курьер: {self.courier}')
            elif self.status==1: lines.append('Курьер: ожидает назначения')
            elif self.status==0: lines.append('Курьер: ещё не назначен')
            lines.append(f'Стоимость доставки: {self.delivery_cost:.2f} руб.')
        else: lines.append('Способ доставки не выбран')
        lines.append(f'Общая стоимость: {self.total_cost:.2f} руб.'); return '\n'.join(lines)

