import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
from services import CustomerService, CourierService, Catalog, OrderService, PickupPointService
from delivery import StandardDelivery, ExpressDelivery, PickupDelivery
from order_menus import AddressSelectMenu
from main import ConsoleMenu


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.customers = CustomerService()
        self.couriers = CourierService()
        self.catalog = Catalog()
        self.pickups = PickupPointService()
        self.orders = OrderService(self.couriers, self.pickups)
        self.customer = self.customers.add_customer('Иван', 'Иванов', '+79000000001')
        self.product = self.catalog.add_product('Тетрадь', 100)
        self.courier = self.couriers.add_courier('Пётр', 'Петров', '+79000000002')

    def make_order(self, method=None, confirm=True):
        order = self.orders.create_order(self.customer)
        order.add_item(self.product, 1)
        order.set_delivery(method or StandardDelivery(), address='Тестовая, 10')
        self.orders.save_order(order)
        if confirm:
            self.orders.confirm_order(order.order_id)
        return order

    def test_customer_registration(self):
        customer = self.customers.add_customer('Анна', 'Смирнова', '+79000000003')
        self.assertEqual(customer.customer_id, 2)
        self.assertEqual(customer.name, 'Анна')

    def test_duplicate_phone(self):
        with self.assertRaises(ValueError):
            self.customers.add_customer('Пётр', 'Сидоров', '89000000001')

    def test_add_duplicate_item(self):
        order = self.orders.create_order(self.customer)
        order.add_item(self.product, 2)
        order.add_item(self.product, 3)
        self.assertEqual(len(order.items), 1)
        self.assertEqual(order.items[0].quantity, 5)
        self.assertEqual(order.items_cost, 500)

    def test_update_quantity(self):
        order = self.make_order(confirm=False)
        order.update_item_quantity(self.product.product_id, 3)
        self.assertEqual(order.items[0].quantity, 3)
        self.assertEqual(order.items_cost, 300)

    def test_remove_item(self):
        order = self.make_order(confirm=False)
        order.remove_item(self.product.product_id)
        self.assertEqual(order.items, [])
        self.assertEqual(order.items_cost, 0)

    def test_delivery_cost(self):
        order = self.orders.create_order(self.customer)
        order.add_item(self.product, 2)
        order.set_delivery(StandardDelivery(), address='Тестовая, 10')
        self.assertEqual(order.total_cost, 500)
        order.set_delivery(ExpressDelivery(), address='Тестовая, 10')
        self.assertEqual(order.total_cost, 800)
        point = self.pickups.add_pickup_point('Тестовая, 15', '09:00–21:00')
        order.set_delivery(PickupDelivery(), pickup_point=point)
        self.assertEqual(order.total_cost, 200)

    def test_courier_assignment(self):
        order = self.make_order()
        self.assertEqual(order.status, 1)
        self.assertIs(order.courier, self.courier)
        self.assertIn(order.order_id, self.courier.orders)

    def test_courier_capacity(self):
        self.courier.add_order(1)
        self.courier.add_order(2)
        self.assertFalse(self.courier.is_available)
        with self.assertRaises(ValueError):
            self.courier.add_order(3)

    def test_express_capacity(self):
        courier = self.couriers.add_courier('А', 'Б', '+79000000004', True)
        for i in range(3):
            courier.add_order(i+1)
        self.assertFalse(courier.is_available)
        with self.assertRaises(ValueError):
            courier.add_order(4)

    def test_invalid_status(self):
        order = self.orders.create_order(self.customer)
        with self.assertRaises(ValueError):
            order.change_status(4)
        self.assertEqual(order.status, 0)

    def test_automatic_distribution(self):
        first, second, third = [self.make_order() for _ in range(3)]
        self.assertIs(first.courier, self.courier)
        self.assertIs(second.courier, self.courier)
        self.assertIsNone(third.courier)
        self.orders.change_order_status(first.order_id, 2)
        self.orders.change_order_status(first.order_id, 4)
        self.assertIs(third.courier, self.courier)
        self.assertEqual(len(self.courier.orders), 2)
        self.assertNotIn(first.order_id, self.courier.orders)

    def test_confirmed_order_edit(self):
        order = self.make_order()
        with self.assertRaises(ValueError):
            order.add_item(self.product, 2)
        with self.assertRaises(AttributeError):
            order.address = 'Другой адрес'

    def test_pickup_without_courier(self):
        point = self.pickups.add_pickup_point('Тестовая, 10', '09:00–21:00')
        order = self.orders.create_order(self.customer)
        order.add_item(self.product, 1)
        order.set_delivery(PickupDelivery(), pickup_point=point)
        self.orders.save_order(order)
        self.orders.confirm_order(order.order_id)
        self.assertIsNone(order.courier)
        self.assertEqual(order.delivery_cost, 0)
        self.orders.change_order_status(order.order_id, 3)
        self.orders.change_order_status(order.order_id, 4)
        self.assertEqual(order.status, 4)

    def test_cancel_order(self):
        order = self.make_order()
        self.orders.cancel_order(order.order_id)
        self.assertEqual(order.status, 5)
        self.assertNotIn(order.order_id, self.courier.orders)
        self.assertTrue(self.courier.is_available)
        order.release_courier()

    def test_wrong_courier_type(self):
        order = self.make_order(ExpressDelivery())
        with self.assertRaises(ValueError):
            order.assign_courier(self.courier)
        self.assertIsNone(order.courier)

    def test_confirm_without_delivery(self):
        order = self.orders.create_order(self.customer)
        order.add_item(self.product, 1)
        self.orders.save_order(order)
        with self.assertRaises(ValueError):
            self.orders.confirm_order(order.order_id)
        self.assertEqual(order.status, 0)

    def test_invalid_quantity(self):
        order = self.orders.create_order(self.customer)
        for quantity in (0, -1, 1.5, True):
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                order.add_item(self.product, quantity)
        self.assertFalse(order.items)

    def test_invalid_price(self):
        for price in (-1, float('nan'), float('inf')):
            with self.subTest(price=price), self.assertRaises(ValueError):
                self.catalog.add_product('Товар', price)

    def test_item_copy(self):
        order = self.make_order()
        order.items[0].set_quantity(99)
        self.assertEqual(order.items[0].quantity, 1)
        self.assertEqual(order.items_cost, 100)

    def test_confirmation_queue(self):
        first, second = self.make_order(), self.make_order()
        draft1, draft2 = self.make_order(confirm=False), self.make_order(confirm=False)
        self.orders.confirm_order(draft2.order_id)
        self.orders.confirm_order(draft1.order_id)
        self.assertEqual(self.orders.get_waiting_orders(), [draft2, draft1])
        self.orders.cancel_order(first.order_id)
        self.assertIs(draft2.courier, self.courier)
        self.assertIsNone(draft1.courier)

    def test_new_courier_distribution(self):
        order = self.make_order(ExpressDelivery())
        self.assertIsNone(order.courier)
        courier = self.couriers.add_courier('А', 'Б', '+79000000004', True)
        self.assertIs(order.courier, courier)

    def test_reassign_courier(self):
        order = self.make_order()
        other = self.couriers.add_courier('А', 'Б', '+79000000004')
        self.orders.assign_courier(order.order_id, other.courier_id)
        self.assertIs(order.courier, other)
        self.assertNotIn(order.order_id, self.courier.orders)
        self.assertIn(order.order_id, other.orders)

    def test_pickup_delete(self):
        point = self.pickups.add_pickup_point('Тестовая, 10', '09:00–21:00')
        order = self.orders.create_order(self.customer)
        order.add_item(self.product, 1)
        order.set_delivery(PickupDelivery(), pickup_point=point)
        self.orders.save_order(order)
        with self.assertRaises(ValueError):
            self.pickups.remove_pickup_point(point.pickup_id)
        self.orders.cancel_order(order.order_id)
        self.pickups.remove_pickup_point(point.pickup_id)
        self.assertEqual(order.pickup_point.address, 'Тестовая, 10')

    def test_address_back(self):
        self.make_order()
        with patch('builtins.input', side_effect=['2', '', '0']), redirect_stdout(StringIO()):
            self.assertIsNone(AddressSelectMenu(self.customer, self.orders).run())

    def test_console_customer_flow(self):
        app = ConsoleMenu(test_mode=True)
        commands = ['1','89000000001','3','1','2','0','1','Тестовая, 10','1','5','1','0','0','0','0']
        with patch('builtins.input', side_effect=commands), redirect_stdout(StringIO()) as out:
            app.run()
        self.assertEqual(len(app.order_service.get_all_orders()), 1)
        self.assertEqual(app.order_service.get_order(1).total_cost, 500)
        self.assertIn('Курьер:', out.getvalue())

    def test_console_employee_flow(self):
        app = ConsoleMenu(test_mode=True)
        commands = ['3','1','2','0','2','2','0','3','3','0','4','2','0','5','3','0','0','0']
        with patch('builtins.input', side_effect=commands), redirect_stdout(StringIO()) as out:
            app.run()
        self.assertIn('КУРЬЕРЫ', out.getvalue())
        self.assertNotIn('Ошибка:', out.getvalue())


if __name__ == '__main__':
    unittest.main(verbosity=2, exit=False)
    input("\nНажмите Enter для выхода...")
