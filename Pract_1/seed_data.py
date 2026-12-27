def load_test_data(customer_service,catalog,courier_service,pickup_service):
    for name,surname,phone in [('Иван','Иванов','+79000000001'),('Пётр','Петров','+79000000002'),('Анна','Смирнова','+79000000003')]: customer_service.add_customer(name,surname,phone)
    for name,price in [('Тетрадь',100),('Ручка',40),('Карандаш',30),('Пенал',350),('Рюкзак',2500)]: catalog.add_product(name,price)
    for name,surname,phone,express in [('Александр','Соколов','+79000000011',False),('Дмитрий','Волков','+79000000012',False),('Михаил','Кузнецов','+79000000013',False),('Андрей','Попов','+79000000014',True),('Сергей','Орлов','+79000000015',True)]: courier_service.add_courier(name,surname,phone,express)
    for address,hours in [('ул. Ленина, д. 10','09:00–21:00'),('ул. Мира, д. 25','10:00–22:00'),('ул. Садовая, д. 7','08:00–20:00')]: pickup_service.add_pickup_point(address,hours)

