-- Тестовые данные. Пароли: admin / admin123, ivanov / client123 (в БД хранятся SHA-256 хеши)
INSERT INTO clients (fio, phone) VALUES
 ('Иванов Иван Петрович',   '+7 900 111-22-33'),
 ('Петрова Анна Сергеевна', '+7 900 444-55-66'),
 ('Сидоров Пётр Олегович',  '+7 900 777-88-99');

INSERT INTO bikes (model, bike_type, hourly_price, status) VALUES
 ('Stels Navigator 500',  'Городской', 150, 'Свободен'),
 ('Forward Apache 29',    'Горный',    250, 'В прокате'),
 ('Cube Reaction 27.5',   'Горный',    300, 'Свободен'),
 ('Format 5222',          'Шоссейный', 280, 'Свободен'),
 ('Электро Xiaomi Mi',    'Электро',   450, 'В прокате'),
 ('Детский Novatrack 20', 'Детский',   100, 'На обслуживании');

INSERT INTO rentals (client_id, bike_id, start_date, hours, deposit, status, comment, total_sum) VALUES
 (1, 1, '2026-11-10', 3, 1000, 'Завершён', 'Прогулка по набережной', 450),
 (1, 2, '2026-11-25', 4, 1500, 'Активен',  'Парк, лесные тропы',     1000),
 (2, 5, '2026-11-26', 2, 3000, 'Активен',  '',                       900),
 (3, 4, '2026-11-20', 5, 2000, 'Завершён', 'Шоссе за город',         1400);

INSERT INTO users (login, password_hash, role, client_id) VALUES
 ('admin',  '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'admin',  NULL),
 ('ivanov', '186474c1f2c2f735a54c2cf82ee8e87f2a5cd30940e280029363fecedfc5328c', 'client', 1);
