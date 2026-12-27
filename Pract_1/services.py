from utils import normalize_phone, update_person, by_id
from models import Customer, Courier, Product, PickupPoint, Order


class CustomerService:
    def __init__(self): self.__customers=[]; self.__next_id=1
    def add_customer(self,name,surname,phone):
        if self.find_by_phone(phone): raise ValueError('Телефон уже используется')
        customer=Customer(self.__next_id,name,surname,phone); self.__customers.append(customer); self.__next_id+=1; return customer
    def get_customer(self,customer_id): return by_id(self.__customers,'customer_id',customer_id)
    def get_all_customers(self): return self.__customers.copy()
    def find_by_phone(self,phone): return [p for p in self.__customers if p.phone==normalize_phone(phone)] if self.__customers else self._empty_phone(phone)
    @staticmethod
    def _empty_phone(phone): normalize_phone(phone); return []
    def find_by_name(self,name): return [p for p in self.__customers if p.name.casefold()==name.strip().casefold()]
    def find_by_surname(self,surname): return [p for p in self.__customers if p.surname.casefold()==surname.strip().casefold()]
    def update_customer(self,customer_id,name=None,surname=None,phone=None): return update_person(self.get_customer(customer_id),self.__customers,name,surname,phone)



class CourierService:
    def __init__(self): self.__couriers=[]; self.__next_id=1; self.__on_change=None
    def set_change_callback(self,callback): self.__on_change=callback
    def _notify(self):
        if self.__on_change: self.__on_change()
    def add_courier(self,name,surname,phone,is_express=False):
        if self.find_by_phone(phone): raise ValueError('Телефон уже используется')
        courier=Courier(self.__next_id,name,surname,phone,is_express); self.__couriers.append(courier); self.__next_id+=1; self._notify(); return courier
    def get_courier(self,courier_id): return by_id(self.__couriers,'courier_id',courier_id)
    def get_all_couriers(self): return self.__couriers.copy()
    def find_by_phone(self,phone):
        phone=normalize_phone(phone); return [p for p in self.__couriers if p.phone==phone]
    def find_by_type(self,is_express): return [p for p in self.__couriers if p.is_express==is_express]
    def get_available_couriers(self,is_express): return [p for p in self.find_by_type(is_express) if p.is_available]
    def select_courier(self,is_express): return min(self.get_available_couriers(is_express),key=lambda p:len(p.orders),default=None)
    def update_courier(self,courier_id,name=None,surname=None,phone=None): return update_person(self.get_courier(courier_id),self.__couriers,name,surname,phone)
    def change_courier_type(self,courier_id,is_express): self.get_courier(courier_id).set_express(is_express); self._notify()



class Catalog:
    def __init__(self): self.__products=[]; self.__next_id=1
    def add_product(self,name,price):
        product=Product(self.__next_id,name,price); self.__products.append(product); self.__next_id+=1; return product
    def get_product(self,product_id): return by_id(self.__products,'product_id',product_id)
    def get_all_products(self): return self.__products.copy()
    def remove_product(self,product_id): self.__products.remove(self.get_product(product_id))



class PickupPointService:
    def __init__(self): self.__points=[]; self.__next_id=1; self.__order_service=None
    def bind_orders(self,service): self.__order_service=service
    def add_pickup_point(self,address,working_hours):
        point=PickupPoint(self.__next_id,address,working_hours); self.__points.append(point); self.__next_id+=1; return point
    def get_pickup_point(self,pickup_id): return by_id(self.__points,'pickup_id',pickup_id)
    def get_all_pickup_points(self): return self.__points.copy()
    def remove_pickup_point(self,pickup_id):
        point=self.get_pickup_point(pickup_id)
        if self.__order_service and any(o.status in (0,1,2,3) and o.pickup_point and o.pickup_point.pickup_id==pickup_id for o in self.__order_service.get_all_orders()): raise ValueError('На ПВЗ есть незавершённые заказы')
        self.__points.remove(point)



class OrderService:
    def __init__(self,courier_service,pickup_service=None):
        self.__orders=[]; self.__next_id=1; self.__confirmed=[]; self.courier_service=courier_service; self.pickup_service=pickup_service
        courier_service.set_change_callback(self.distribute_orders)
        if pickup_service: pickup_service.bind_orders(self)
    def create_order(self,customer,address=None): return Order(self.__next_id,customer,address)
    def save_order(self,order):
        if order.order_id!=self.__next_id or order.status!=0 or not order.items: raise ValueError('Нельзя сохранить заказ')
        self._check_pickup(order); order.customer.add_order(order.order_id); self.__orders.append(order); self.__next_id+=1
    def _check_pickup(self,order):
        if self.pickup_service and order.pickup_point: self.pickup_service.get_pickup_point(order.pickup_point.pickup_id)
    def get_order(self,order_id): return by_id(self.__orders,'order_id',order_id)
    def get_all_orders(self): return self.__orders.copy()
    def find_by_customer(self,customer_id): return [o for o in self.__orders if o.customer.customer_id==customer_id]
    def find_by_status(self,status): return [o for o in self.__orders if o.status==status]
    def get_order_status(self,order_id): return self.get_order(order_id).status
    def get_waiting_orders(self):
        return [o for o in self.__confirmed if o.status==1 and o.delivery_method.requires_courier() and o.courier is None]
    def distribute_orders(self):
        for order in self.get_waiting_orders():
            courier=order.delivery_method.select_courier(self.courier_service)
            if courier: order.assign_courier(courier)
    def confirm_order(self,order_id):
        order=self.get_order(order_id); self._check_pickup(order); order.change_status(1); self.__confirmed.append(order); self.distribute_orders()
    def change_order_status(self,order_id,status):
        if type(status) is not int: raise ValueError('Некорректный статус')
        if status==1: self.confirm_order(order_id); return
        order=self.get_order(order_id); order.change_status(status)
        if status in (4,5): order.release_courier(); self.distribute_orders()
    def cancel_order(self,order_id): self.change_order_status(order_id,5)
    def assign_courier(self,order_id,courier_id): self.get_order(order_id).assign_courier(self.courier_service.get_courier(courier_id)); self.distribute_orders()
    def get_last_delivery_address(self,customer_id):
        for order in reversed(self.__confirmed):
            if order.customer.customer_id==customer_id and order.status!=5 and order.delivery_method.requires_courier() and order.address: return order.address
        return None

