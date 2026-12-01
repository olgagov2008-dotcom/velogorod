"""Работа с базой данных велопроката «ВелоГород»."""
import hashlib
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_DIR, "..", "db")


def get_db_path():
    """Путь к файлу БД (можно переопределить переменной VELO_DB)."""
    return os.environ.get("VELO_DB", os.path.join(DB_DIR, "project.db"))


def get_connection():
    """Открывает соединение с включённой проверкой внешних ключей."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(with_seed=False):
    """Создаёт таблицы (и тестовые данные), если их ещё нет."""
    conn = get_connection()
    with open(os.path.join(DB_DIR, "schema.sql"), encoding="utf-8") as schema_file:
        conn.executescript(schema_file.read())
    if with_seed and conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0] == 0:
        with open(os.path.join(DB_DIR, "seed.sql"), encoding="utf-8") as seed_file:
            conn.executescript(seed_file.read())
    conn.commit()
    conn.close()


def hash_password(password):
    """SHA-256 хеш пароля."""
    return hashlib.sha256(password.encode()).hexdigest()


# ---------- клиенты ----------
def get_clients():
    """Все клиенты по алфавиту."""
    conn = get_connection()
    rows = conn.execute("SELECT id, fio, phone FROM clients ORDER BY fio").fetchall()
    conn.close()
    return rows


def get_client(client_id):
    """Клиент по id или None."""
    conn = get_connection()
    row = conn.execute("SELECT id, fio, phone FROM clients WHERE id = ?", (client_id,)).fetchone()
    conn.close()
    return row


def add_client(fio, phone):
    """Добавляет клиента и возвращает его id."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO clients (fio, phone) VALUES (?, ?)", (fio, phone))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id


def update_client(client_id, fio, phone):
    """Обновляет ФИО и телефон клиента."""
    conn = get_connection()
    conn.execute("UPDATE clients SET fio = ?, phone = ? WHERE id = ?", (fio, phone, client_id))
    conn.commit()
    conn.close()


def delete_client(client_id):
    """Удаляет клиента вместе с его учётной записью. False — если у него есть прокаты (внешний ключ)."""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM users WHERE client_id = ?", (client_id,))
        conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        conn.rollback()
        return False
    finally:
        conn.close()


# ---------- велосипеды ----------
def get_bikes(only_free=False):
    """Список велосипедов; only_free=True — только свободные."""
    conn = get_connection()
    sql = "SELECT id, model, bike_type, hourly_price, status FROM bikes"
    if only_free:
        sql += " WHERE status = 'Свободен'"
    rows = conn.execute(sql + " ORDER BY model").fetchall()
    conn.close()
    return rows


def get_bike(bike_id):
    """Велосипед по id или None."""
    conn = get_connection()
    row = conn.execute("SELECT id, model, bike_type, hourly_price, status FROM bikes WHERE id = ?",
                       (bike_id,)).fetchone()
    conn.close()
    return row


def add_bike(model, bike_type, hourly_price):
    """Добавляет велосипед (статус «Свободен»)."""
    conn = get_connection()
    conn.execute("INSERT INTO bikes (model, bike_type, hourly_price) VALUES (?, ?, ?)",
                 (model, bike_type, hourly_price))
    conn.commit()
    conn.close()


def update_bike(bike_id, model, bike_type, hourly_price, status):
    """Обновляет данные и статус велосипеда."""
    conn = get_connection()
    conn.execute("UPDATE bikes SET model = ?, bike_type = ?, hourly_price = ?, status = ? WHERE id = ?",
                 (model, bike_type, hourly_price, status, bike_id))
    conn.commit()
    conn.close()


def delete_bike(bike_id):
    """Удаляет велосипед. False — если он есть в истории прокатов."""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM bikes WHERE id = ?", (bike_id,))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


# ---------- прокаты ----------
_RENTAL_LIST_SQL = ("SELECT rentals.id, clients.fio, bikes.model, rentals.start_date, rentals.hours, "
                    "rentals.status, rentals.total_sum FROM rentals "
                    "JOIN clients ON clients.id = rentals.client_id JOIN bikes ON bikes.id = rentals.bike_id ")


def get_rentals(client_id=None):
    """Список прокатов: все или только одного клиента (если указан client_id)."""
    sql, params = _RENTAL_LIST_SQL, ()
    if client_id is not None:
        sql, params = sql + "WHERE rentals.client_id = ? ", (client_id,)
    conn = get_connection()
    rows = conn.execute(sql + "ORDER BY rentals.id DESC", params).fetchall()
    conn.close()
    return rows


def get_rentals_by_client(client_id):
    """Прокаты одного клиента."""
    return get_rentals(client_id)


def get_rental(rental_id):
    """Прокат по id вместе с клиентом и велосипедом."""
    conn = get_connection()
    row = conn.execute("SELECT rentals.*, clients.fio, clients.phone, bikes.model, bikes.hourly_price "
                       "FROM rentals JOIN clients ON clients.id = rentals.client_id "
                       "JOIN bikes ON bikes.id = rentals.bike_id WHERE rentals.id = ?", (rental_id,)).fetchone()
    conn.close()
    return row


def count_rentals(client_id):
    """Сколько прокатов было у клиента (для скидки)."""
    conn = get_connection()
    total = conn.execute("SELECT COUNT(*) FROM rentals WHERE client_id = ?", (client_id,)).fetchone()[0]
    conn.close()
    return total


def add_rental(client_id, bike_id, start_date, hours, deposit, comment, total_sum):
    """Создаёт прокат и помечает велосипед как «В прокате» одной транзакцией."""
    conn = get_connection()
    try:
        cursor = conn.execute("INSERT INTO rentals (client_id, bike_id, start_date, hours, deposit, comment, "
                              "total_sum) VALUES (?, ?, ?, ?, ?, ?, ?)",
                              (client_id, bike_id, start_date, hours, deposit, comment, total_sum))
        conn.execute("UPDATE bikes SET status = 'В прокате' WHERE id = ?", (bike_id,))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def finish_rental(rental_id):
    conn = get_connection()
    row = conn.execute("SELECT bike_id, status FROM rentals WHERE id = ?", (rental_id,)).fetchone()
    if row is None or row["status"] != "Активен":
        conn.close()
        return False
    conn.execute("UPDATE rentals SET status = 'Завершён' WHERE id = ?", (rental_id,))
    conn.execute("UPDATE bikes SET status = 'Свободен' WHERE id = ?", (row["bike_id"],))
    conn.commit()
    conn.close()
    return True


def delete_rental(rental_id):
    conn = get_connection()
    row = conn.execute("SELECT bike_id, status FROM rentals WHERE id = ?", (rental_id,)).fetchone()
    if row is None:
        conn.close()
        return False
    conn.execute("DELETE FROM rentals WHERE id = ?", (rental_id,))
    if row["status"] == "Активен":
        conn.execute("UPDATE bikes SET status = 'Свободен' WHERE id = ?", (row["bike_id"],))
    conn.commit()
    conn.close()
    return True


# ---------- пользователи ----------
def check_login(login, password):
    """Возвращает строку пользователя при верных логине и пароле, иначе None."""
    conn = get_connection()
    row = conn.execute("SELECT id, role, client_id FROM users WHERE login = ? AND password_hash = ?",
                       (login, hash_password(password))).fetchone()
    conn.close()
    return row


def register_client_user(login, password, fio, phone):
    """Создаёт клиента и учётную запись (роль client) одной транзакцией."""
    conn = get_connection()
    try:
        cursor = conn.execute("INSERT INTO clients (fio, phone) VALUES (?, ?)", (fio, phone))
        client_id = cursor.lastrowid
        conn.execute("INSERT INTO users (login, password_hash, role, client_id) VALUES (?, ?, 'client', ?)",
                     (login, hash_password(password), client_id))
        conn.commit()
        return client_id
    except sqlite3.IntegrityError:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_stats():
    """Сводные числа для панели администратора."""
    conn = get_connection()
    stats = {
        "clients": conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0],
        "bikes": conn.execute("SELECT COUNT(*) FROM bikes").fetchone()[0],
        "free_bikes": conn.execute("SELECT COUNT(*) FROM bikes WHERE status = 'Свободен'").fetchone()[0],
        "active": conn.execute("SELECT COUNT(*) FROM rentals WHERE status = 'Активен'").fetchone()[0],
        "revenue": conn.execute("SELECT COALESCE(SUM(total_sum), 0) FROM rentals").fetchone()[0],
    }
    conn.close()
    return stats


if __name__ == "__main__":
    init_db(with_seed=True)
    for client_row in get_clients():
        print(tuple(client_row))
