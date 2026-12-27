from menu_utils import menu, select_object
from utils import by_id
from models import ORDER_STATUSES
from customer_menus import CustomerMenu
from order_menus import OrderCreateMenu, OrderEditMenu


class CatalogMenu:
    def __init__(self,catalog): self.catalog=catalog
    def add(self): print(self.catalog.add_product(input('Название: '),float(input('Цена: '))))
    def remove(self):
        product=select_object(self.catalog.get_all_products(),'product_id')
        if product: self.catalog.remove_product(product.product_id); print('Товар удалён')
    def show(self):
        products=self.catalog.get_all_products()
        if not products: print('Каталог пуст')
        for product in products: print(product)
    def run(self): menu('КАТАЛОГ',{'1':('Добавить товар',self.add),'2':('Удалить товар',self.remove),'3':('Показать каталог',self.show)})



class CourierEditMenu:
    def __init__(self,courier,courier_service,order_service): self.courier=courier; self.service=courier_service; self.orders=order_service
    def edit(self,field,label): self.service.update_courier(self.courier.courier_id,**{field:input(label+': ')}); print('Данные изменены')
    def change_type(self):
        choice=input('1. Обычный; 2. Экспресс; 0. Назад: ').strip()
        if choice=='0': return
        if choice not in ('1','2'): raise ValueError('Некорректный тип')
        self.service.change_courier_type(self.courier.courier_id,choice=='2'); print('Тип изменён')
    def run(self): menu('РЕДАКТИРОВАНИЕ КУРЬЕРА',{'1':('Имя',lambda:self.edit('name','Имя')),'2':('Фамилия',lambda:self.edit('surname','Фамилия')),'3':('Телефон',lambda:self.edit('phone','Телефон')),'4':('Тип',self.change_type)},lambda:print(self.courier))



class CourierMenu:
    def __init__(self,courier_service,order_service): self.couriers=courier_service; self.orders=order_service
    def add_courier(self):
        name=input('Имя: '); surname=input('Фамилия: '); phone=input('Телефон: '); choice=input('1. Обычный; 2. Экспресс; 0. Назад: ').strip()
        if choice=='0': return
        if choice not in ('1','2'): raise ValueError('Некорректный тип')
        print(self.couriers.add_courier(name,surname,phone,choice=='2'))
    def print_couriers(self,couriers):
        if not couriers: print('Курьеры не найдены')
        for courier in couriers: print(f'{courier} | Загрузка: {len(courier.orders)}/{courier.max_orders} | Свободно: {courier.free_slots}')
    def show_couriers(self): self.print_couriers(self.couriers.get_all_couriers())
    def show_available_couriers(self): self.print_couriers([c for c in self.couriers.get_all_couriers() if c.is_available])
    def edit_courier(self):
        courier=select_object(self.couriers.get_all_couriers(),'courier_id')
        if courier: CourierEditMenu(courier,self.couriers,self.orders).run()
    def show_courier_orders(self):
        courier=select_object(self.couriers.get_all_couriers(),'courier_id')
        if courier:
            if not courier.orders: print('Активных заказов нет')
            for order_id in courier.orders: print(self.orders.get_order(order_id))
    def run(self): menu('КУРЬЕРЫ',{'1':('Добавить курьера',self.add_courier),'2':('Все курьеры',self.show_couriers),'3':('Свободные курьеры',self.show_available_couriers),'4':('Изменить данные',self.edit_courier),'5':('Заказы курьера',self.show_courier_orders)})



class PickupPointMenu:
    def __init__(self,pickup_service,order_service): self.pickups=pickup_service; self.orders=order_service
    def add(self): print(self.pickups.add_pickup_point(input('Адрес: '),input('Часы работы: ')))
    def remove(self):
        point=select_object(self.pickups.get_all_pickup_points(),'pickup_id')
        if point: self.pickups.remove_pickup_point(point.pickup_id); print('ПВЗ удалён')
    def show(self):
        points=self.pickups.get_all_pickup_points()
        if not points: print('ПВЗ нет')
        for point in points: print(point)
    def run(self): menu('ПВЗ',{'1':('Добавить',self.add),'2':('Удалить',self.remove),'3':('Все ПВЗ',self.show)})



class EmployeeOrderMenu:
    def __init__(self,order,order_service,catalog,courier_service,pickup_service): self.order=order; self.orders=order_service; self.catalog=catalog; self.couriers=courier_service; self.pickups=pickup_service
    def change_status(self):
        statuses=self.order.get_available_statuses()
        for status in statuses: print(f'{status}. {ORDER_STATUSES[status]}')
        choice=int(input('Новый статус (0 — назад): '))
        if choice==0: return
        if choice not in statuses: raise ValueError('Недопустимый статус')
        self.orders.change_order_status(self.order.order_id,choice); print('Статус изменён')
    def assign_courier(self):
        available=[c for c in self.couriers.get_all_couriers() if c.is_available and self.order.delivery_method.accepts_courier(c) and c is not self.order.courier]
        courier=select_object(available,'courier_id')
        if courier: self.orders.assign_courier(self.order.order_id,courier.courier_id); print('Курьер назначен')
    def actions(self):
        actions={}
        if self.order.status==0: actions['1']=('Редактировать заказ',lambda:OrderEditMenu(self.order,self.orders,self.catalog,self.couriers,self.pickups).run())
        if self.order.get_available_statuses(): actions['2']=('Изменить статус',self.change_status)
        if self.order.status in (1,2) and self.order.delivery_method.requires_courier(): actions['3']=('Назначить или заменить курьера',self.assign_courier)
        return actions
    def run(self): menu('УПРАВЛЕНИЕ ЗАКАЗОМ',self.actions,lambda:print(self.order))



class OrderMenu:
    def __init__(self,order_service,customer_service,catalog,courier_service,pickup_service): self.orders=order_service; self.customers=customer_service; self.catalog=catalog; self.couriers=courier_service; self.pickups=pickup_service
    def create_order(self):
        customer=select_object(self.customers.get_all_customers(),'customer_id')
        if customer: OrderCreateMenu(customer,self.orders,self.catalog,self.couriers,self.pickups).run()
    def open_order(self,order_id): EmployeeOrderMenu(self.orders.get_order(order_id),self.orders,self.catalog,self.couriers,self.pickups).run()
    def show_orders(self,source):
        running=True
        while running:
            orders=source()
            if not orders: print('Список заказов пуст'); return
            for order in orders:
                print(f'№{order.order_id} | {order.customer} | {ORDER_STATUSES[order.status]} | {order.total_cost:.2f} руб.')
                if order.courier: print(f'Курьер: {order.courier}')
                elif order.status==1 and order.delivery_method.requires_courier(): print('Ожидает курьера')
            try:
                choice=int(input('ID заказа (0 — назад): '))
                if choice==0: running=False
                else: self.open_order(by_id(orders,'order_id',choice).order_id)
            except ValueError as error: print(f'Ошибка: {error}')
    def show_orders_by_status(self,statuses): self.show_orders(lambda:[o for o in self.orders.get_all_orders() if o.status in statuses])
    def find_order(self):
        choice=int(input('ID заказа (0 — назад): '))
        if choice: self.open_order(choice)
    def run(self): menu('ЗАКАЗЫ',{'1':('Создать заказ',self.create_order),'2':('Все заказы',lambda:self.show_orders(self.orders.get_all_orders)),'3':('Поиск по ID',self.find_order),'4':('Черновики',lambda:self.show_orders_by_status((0,))),'5':('Активные',lambda:self.show_orders_by_status((1,2,3))),'6':('История',lambda:self.show_orders_by_status((4,5))),'7':('Ожидающие курьера',lambda:self.show_orders(self.orders.get_waiting_orders))})



class EmployeeMenu:
    def __init__(self,customer_service,order_service,catalog,courier_service,pickup_service): self.customers=customer_service; self.orders=order_service; self.catalog=catalog; self.couriers=courier_service; self.pickups=pickup_service
    def run(self): menu('МЕНЮ СОТРУДНИКА',{'1':('Управление покупателями',lambda:CustomerMenu(self.customers,self.orders).run()),'2':('Управление заказами',lambda:OrderMenu(self.orders,self.customers,self.catalog,self.couriers,self.pickups).run()),'3':('Управление каталогом',lambda:CatalogMenu(self.catalog).run()),'4':('Управление курьерами',lambda:CourierMenu(self.couriers,self.orders).run()),'5':('Управление ПВЗ',lambda:PickupPointMenu(self.pickups,self.orders).run())})

