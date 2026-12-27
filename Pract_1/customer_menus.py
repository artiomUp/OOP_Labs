from menu_utils import menu, select_object
from utils import by_id
from models import ORDER_STATUSES
from order_menus import OrderCreateMenu, CustomerOrdersMenu


class CustomerEditMenu:
    def __init__(self,customer,customer_service): self.customer=customer; self.service=customer_service
    def edit(self,field,label):
        self.service.update_customer(self.customer.customer_id,**{field:input(label+': ')}); print('Данные изменены')
    def run(self):
        menu('РЕДАКТИРОВАНИЕ ПОКУПАТЕЛЯ',{'1':('Имя',lambda:self.edit('name','Имя')),'2':('Фамилия',lambda:self.edit('surname','Фамилия')),'3':('Телефон',lambda:self.edit('phone','Телефон'))},lambda:print(self.customer))



class PersonalMenu:
    def __init__(self,customer,customer_service,order_service,catalog,courier_service,pickup_service): self.customer=customer; self.customers=customer_service; self.orders=order_service; self.catalog=catalog; self.couriers=courier_service; self.pickups=pickup_service
    def show_orders(self,mode): CustomerOrdersMenu(self.customer,self.orders,mode,self.catalog,self.couriers,self.pickups).run()
    def run(self):
        menu('ЛИЧНЫЙ КАБИНЕТ',{'1':('Личные данные',lambda:print(self.customer)),'2':('Изменить данные',lambda:CustomerEditMenu(self.customer,self.customers).run()),'3':('Создать заказ',lambda:OrderCreateMenu(self.customer,self.orders,self.catalog,self.couriers,self.pickups).run()),'4':('Черновики',lambda:self.show_orders('unconfirmed')),'5':('Активные заказы',lambda:self.show_orders('active')),'6':('История',lambda:self.show_orders('history'))})



class CustomerMenu:
    def __init__(self,customer_service,order_service): self.customers=customer_service; self.orders=order_service
    def add(self): print(self.customers.add_customer(input('Имя: '),input('Фамилия: '),input('Телефон: ')))
    def show(self,customers=None):
        customers=self.customers.get_all_customers() if customers is None else customers
        if not customers: print('Покупатели не найдены')
        for customer in customers: print(customer)
    def edit(self):
        customer=select_object(self.customers.get_all_customers(),'customer_id')
        if customer: CustomerEditMenu(customer,self.customers).run()
    def show_orders(self):
        customer=select_object(self.customers.get_all_customers(),'customer_id')
        if customer:
            orders=self.orders.find_by_customer(customer.customer_id)
            for order in orders: print(order)
            if not orders: print('Заказов нет')
    def run(self):
        menu('ПОКУПАТЕЛИ',{'1':('Добавить',self.add),'2':('Показать всех',self.show),'3':('Поиск по ID',lambda:print(self.customers.get_customer(int(input('ID: '))))),'4':('Поиск по имени',lambda:self.show(self.customers.find_by_name(input('Имя: ')))),'5':('Поиск по фамилии',lambda:self.show(self.customers.find_by_surname(input('Фамилия: ')))),'6':('Поиск по телефону',lambda:self.show(self.customers.find_by_phone(input('Телефон: ')))),'7':('Редактировать',self.edit),'8':('Заказы покупателя',self.show_orders)})

