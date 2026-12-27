from menu_utils import menu, select_object
from utils import by_id
from models import ORDER_STATUSES
from delivery import StandardDelivery, ExpressDelivery, PickupDelivery


class OrderItemsMenu:
    def __init__(self,order,catalog): self.order=order; self.catalog=catalog
    def run(self):
        if self.order.status!=0: raise ValueError('Заказ нельзя редактировать')
        running=True
        while running:
            print('\n===== ТОВАРЫ =====')
            for product in self.catalog.get_all_products(): print(product)
            print('В заказе:')
            for item in self.order.items: print(item)
            print(f'Стоимость товаров: {self.order.items_cost:.2f} руб.')
            print('-1. Изменить количество\n-2. Удалить товар\n0. Закончить')
            try:
                choice=int(input('Введите ID товара или команду: '))
                if choice==0: running=False
                elif choice==-1: self.order.update_item_quantity(int(input('ID товара: ')),int(input('Количество: ')))
                elif choice==-2: self.order.remove_item(int(input('ID товара: ')))
                elif choice>0: self.order.add_item(self.catalog.get_product(choice),int(input('Количество: ')))
                else: print('Некорректный выбор')
            except ValueError as error: print(f'Ошибка: {error}')



class DeliverySelectMenu:
    def __init__(self,courier_service,pickup_service): self.couriers=courier_service; self.pickups=pickup_service
    def run(self):
        running=True; selected=None
        while running:
            methods={'1':StandardDelivery(),'2':ExpressDelivery()}
            if self.pickups.get_all_pickup_points(): methods['3']=PickupDelivery()
            print('\n===== СПОСОБ ДОСТАВКИ =====')
            for key,method in methods.items():
                print(f'{key}. {method} | {method.calculate_cost()} руб. | {method.calculate_time()}')
                if not method.is_available(self.couriers,self.pickups): print('Внимание! Возможна задержка доставки')
            print('0. Назад'); choice=input('Выберите способ: ').strip()
            if choice=='0': running=False
            elif choice in methods: selected=methods[choice]; running=False
            else: print('Некорректный выбор')
        return selected



class AddressSelectMenu:
    def __init__(self,customer,order_service): self.customer=customer; self.service=order_service
    def run(self):
        last=self.service.get_last_delivery_address(self.customer.customer_id); running=True; selected=None
        while running:
            if last:
                print(f'1. {last}\n2. Ввести новый адрес\n0. Назад'); choice=input('Выберите действие: ').strip()
                if choice=='0': running=False; continue
                if choice=='1': selected=last; running=False; continue
                if choice!='2': print('Некорректный выбор'); continue
            address=input('Введите адрес (0 — назад): ').strip()
            if address=='0': running=False
            elif address: selected=address; running=False
            else: print('Адрес не может быть пустым')
        return selected



class PickupSelectMenu:
    def __init__(self,pickup_service): self.service=pickup_service
    def run(self):
        running=True; selected=None
        while running:
            try:
                selected=select_object(self.service.get_all_pickup_points(),'pickup_id'); running=False
            except ValueError as error: print(f'Ошибка: {error}')
        return selected



class OrderDeliveryMenu:
    def __init__(self,order,order_service,courier_service,pickup_service): self.order=order; self.orders=order_service; self.couriers=courier_service; self.pickups=pickup_service
    def run(self):
        running=True; selected=False
        while running:
            method=DeliverySelectMenu(self.couriers,self.pickups).run()
            if method is None: running=False; continue
            if method.requires_courier():
                address=AddressSelectMenu(self.order.customer,self.orders).run()
                if address is None: continue
                self.order.set_delivery(method,address=address)
            else:
                point=PickupSelectMenu(self.pickups).run()
                if point is None: continue
                self.order.set_delivery(method,pickup_point=point)
            selected=True; running=False
        return selected



class OrderCreateMenu:
    def __init__(self,customer,order_service,catalog,courier_service,pickup_service): self.customer=customer; self.orders=order_service; self.catalog=catalog; self.couriers=courier_service; self.pickups=pickup_service
    def run(self):
        if not self.catalog.get_all_products(): print('Каталог пуст'); return
        order=self.orders.create_order(self.customer)
        OrderItemsMenu(order,self.catalog).run()
        if not order.items: print('Создание заказа отменено'); return
        if not OrderDeliveryMenu(order,self.orders,self.couriers,self.pickups).run(): print('Создание заказа отменено'); return
        self.finish_order(order)
    def finish_order(self,order):
        running=True
        while running:
            print(order); print('1. Подтвердить\n2. Сохранить черновик\n0. Отказаться')
            choice=input('Выберите действие: ').strip()
            try:
                if choice=='0': running=False
                elif choice in ('1','2'):
                    self.orders.save_order(order); running=False
                    if choice=='1': self.orders.confirm_order(order.order_id)
                    print('Заказ сохранён')
                else: print('Некорректный выбор')
            except ValueError as error: print(f'Ошибка: {error}')



class OrderEditMenu:
    def __init__(self,order,order_service,catalog,courier_service,pickup_service): self.order=order; self.orders=order_service; self.catalog=catalog; self.couriers=courier_service; self.pickups=pickup_service
    def edit_items(self): OrderItemsMenu(self.order,self.catalog).run()
    def edit_delivery(self): OrderDeliveryMenu(self.order,self.orders,self.couriers,self.pickups).run()
    def edit_address(self):
        method=self.order.delivery_method
        if method is None: raise ValueError('Способ доставки не выбран')
        if method.requires_courier():
            address=AddressSelectMenu(self.order.customer,self.orders).run()
            if address is not None: self.order.set_delivery(method,address=address); print('Адрес изменён')
        else:
            point=PickupSelectMenu(self.pickups).run()
            if point is not None: self.order.set_delivery(method,pickup_point=point); print('ПВЗ изменён')
    def run(self):
        running=True
        while running and self.order.status==0:
            print(self.order); print('1. Товары\n2. Доставка\n3. Адрес или ПВЗ\n4. Подтвердить\n5. Отменить\n0. Назад')
            choice=input('Выберите действие: ').strip()
            try:
                if choice=='0': running=False
                elif choice=='1': self.edit_items()
                elif choice=='2': self.edit_delivery()
                elif choice=='3': self.edit_address()
                elif choice=='4': self.orders.confirm_order(self.order.order_id)
                elif choice=='5': self.orders.cancel_order(self.order.order_id)
                else: print('Некорректный выбор')
            except ValueError as error: print(f'Ошибка: {error}')



class CustomerOrderMenu:
    def __init__(self,order,order_service): self.order=order; self.orders=order_service
    def run(self):
        running=True
        while running:
            print(self.order)
            if self.order.status in (1,3): print('1. Отменить заказ')
            print('0. Назад'); choice=input('Выберите действие: ').strip()
            if choice=='0': running=False
            elif choice=='1' and self.order.status in (1,3): self.orders.cancel_order(self.order.order_id); running=False
            else: print('Некорректный выбор')



class CustomerOrdersMenu:
    def __init__(self,customer,order_service,mode,catalog,courier_service,pickup_service): self.customer=customer; self.orders=order_service; self.mode=mode; self.catalog=catalog; self.couriers=courier_service; self.pickups=pickup_service
    def run(self):
        statuses={'unconfirmed':(0,),'active':(1,2,3),'history':(4,5)}[self.mode]; running=True
        while running:
            orders=[o for o in self.orders.find_by_customer(self.customer.customer_id) if o.status in statuses]
            if not orders: print('Список заказов пуст'); return
            for order in orders:
                print(f'\nЗаказ №{order.order_id} | {ORDER_STATUSES[order.status]} | {order.total_cost:.2f} руб.')
                if self.mode=='active':
                    print(f'Доставка: {order.delivery_method}')
                    if order.delivery_method.requires_courier(): print(f'Курьер: {order.courier}' if order.courier else 'Курьер: ожидает назначения')
                    else: print(f'ПВЗ: {order.address}')
            try:
                choice=int(input('ID заказа (0 — назад): '))
                if choice==0: running=False; continue
                order=by_id(orders,'order_id',choice)
                if self.mode=='unconfirmed': OrderEditMenu(order,self.orders,self.catalog,self.couriers,self.pickups).run()
                elif self.mode=='active': CustomerOrderMenu(order,self.orders).run()
                else: print(order); input('Enter — назад')
            except ValueError as error: print(f'Ошибка: {error}')

