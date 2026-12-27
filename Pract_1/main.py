from services import CustomerService, CourierService, Catalog, PickupPointService, OrderService
from menu_utils import menu
from customer_menus import PersonalMenu
from employee_menus import EmployeeMenu
from seed_data import load_test_data


class ConsoleMenu:
    def __init__(self,test_mode=True):
        self.customer_service=CustomerService(); self.catalog=Catalog(); self.courier_service=CourierService(); self.pickup_service=PickupPointService(); self.order_service=OrderService(self.courier_service,self.pickup_service)
        if test_mode: load_test_data(self.customer_service,self.catalog,self.courier_service,self.pickup_service)
    def personal(self,customer): PersonalMenu(customer,self.customer_service,self.order_service,self.catalog,self.courier_service,self.pickup_service).run()
    def login(self):
        customers=self.customer_service.find_by_phone(input('Телефон: '))
        if not customers: raise ValueError('Покупатель не найден')
        self.personal(customers[0])
    def register(self): self.personal(self.customer_service.add_customer(input('Имя: '),input('Фамилия: '),input('Телефон: ')))
    def run(self): menu('ГЛАВНОЕ МЕНЮ',{'1':('Войти по телефону',self.login),'2':('Регистрация',self.register),'3':('Меню сотрудника',lambda:EmployeeMenu(self.customer_service,self.order_service,self.catalog,self.courier_service,self.pickup_service).run())})



if __name__=='__main__':
    import sys
    ConsoleMenu(test_mode='--empty' not in sys.argv).run()

