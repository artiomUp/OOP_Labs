from abc import ABC, abstractmethod


class DeliveryMethod(ABC):
    @abstractmethod
    def calculate_cost(self): pass
    @abstractmethod
    def calculate_time(self): pass
    @abstractmethod
    def requires_courier(self): pass
    @abstractmethod
    def is_available(self,courier_service,pickup_service): pass
    @abstractmethod
    def select_courier(self,courier_service): pass
    @abstractmethod
    def accepts_courier(self,courier): pass



class StandardDelivery(DeliveryMethod):
    def calculate_cost(self): return 300
    def calculate_time(self): return 'В течение 5 дней'
    def requires_courier(self): return True
    def is_available(self,courier_service,pickup_service): return bool(courier_service.get_available_couriers(False))
    def select_courier(self,courier_service): return courier_service.select_courier(False)
    def accepts_courier(self,courier): return not courier.is_express
    def __str__(self): return 'Стандартная доставка'



class ExpressDelivery(DeliveryMethod):
    def calculate_cost(self): return 600
    def calculate_time(self): return 'В течение дня'
    def requires_courier(self): return True
    def is_available(self,courier_service,pickup_service): return bool(courier_service.get_available_couriers(True))
    def select_courier(self,courier_service): return courier_service.select_courier(True)
    def accepts_courier(self,courier): return courier.is_express
    def __str__(self): return 'Экспресс-доставка'



class PickupDelivery(DeliveryMethod):
    def calculate_cost(self): return 0
    def calculate_time(self): return '2–3 дня'
    def requires_courier(self): return False
    def is_available(self,courier_service,pickup_service): return bool(pickup_service.get_all_pickup_points())
    def select_courier(self,courier_service): return None
    def accepts_courier(self,courier): return False
    def __str__(self): return 'Самовывоз'

