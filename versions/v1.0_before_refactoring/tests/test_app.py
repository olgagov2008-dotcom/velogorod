"""Функциональные и интеграционные тесты (ЛР 14, 25, 26) через тестовый клиент Flask."""
import logging
import sqlite3
from datetime import date

import app as app_module
import db


def q(sql, *args):
    conn = db.get_connection()
    rows = conn.execute(sql, args).fetchall()
    conn.close()
    return rows


# ---------- вход и роли ----------
def test_login_admin_ok(client):
    r = client.post("/login", data={"login": "admin", "password": "admin123"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/rentals")


def test_login_wrong_password(client):
    r = client.post("/login", data={"login": "admin", "password": "wrong"})
    assert r.status_code == 200 and "Неверный логин или пароль" in r.get_data(as_text=True)


def test_anonymous_redirected_to_login(client):
    r = client.get("/rentals")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_client_forbidden_on_admin_pages(user):
    for url in ("/admin", "/clients", "/add_client", "/add_bike"):
        assert user.get(url).status_code == 403, url


def test_client_cannot_delete(user):
    assert user.post("/delete_client/2").status_code == 403
    assert q("SELECT COUNT(*) FROM clients WHERE id = 2")[0][0] == 1


def test_admin_sees_admin_page(admin):
    assert admin.get("/admin").status_code == 200


def test_logout_clears_session(admin):
    admin.get("/logout")
    assert admin.get("/admin").status_code == 302


# ---------- регистрация ----------
def test_register_ok_and_login(client):
    r = client.post("/register", data={"fio": "Новиков Олег", "phone": "+7 911 000-11-22", "login": "novikov",
                                       "password": "secret1"})
    assert r.status_code == 302
    r = client.post("/login", data={"login": "novikov", "password": "secret1"})
    assert r.status_code == 302


def test_register_duplicate_login(client):
    data = {"fio": "Новиков Олег", "phone": "+7 911 000-11-22", "login": "ivanov", "password": "secret1"}
    assert "занят" in client.post("/register", data=data).get_data(as_text=True)


def test_register_short_password(client):
    data = {"fio": "Новиков Олег", "phone": "+7 911 000-11-22", "login": "novikov", "password": "123"}
    assert "минимум 6" in client.post("/register", data=data).get_data(as_text=True)


# ---------- клиенты: CRUD ----------
def test_add_client(admin):
    admin.post("/add_client", data={"fio": "Орлов Павел", "phone": "+7 900 123-45-67"})
    assert q("SELECT COUNT(*) FROM clients WHERE fio = 'Орлов Павел'")[0][0] == 1


def test_add_client_empty_fio_rejected(admin):
    before = q("SELECT COUNT(*) FROM clients")[0][0]
    r = admin.post("/add_client", data={"fio": "   ", "phone": "+7 900 123-45-67"})
    assert r.status_code == 200 and "ФИО" in r.get_data(as_text=True)
    assert q("SELECT COUNT(*) FROM clients")[0][0] == before


def test_add_client_bad_phone_rejected(admin):
    before = q("SELECT COUNT(*) FROM clients")[0][0]
    admin.post("/add_client", data={"fio": "Орлов Павел", "phone": "abc"})
    assert q("SELECT COUNT(*) FROM clients")[0][0] == before


def test_edit_client(admin):
    admin.post("/edit_client/2", data={"fio": "Петрова Анна Сергеевна", "phone": "+7 999 000-00-00"})
    assert q("SELECT phone FROM clients WHERE id = 2")[0][0] == "+7 999 000-00-00"


def test_edit_missing_client_404(admin):
    assert admin.get("/edit_client/999").status_code == 404


def test_delete_client_with_rentals_blocked(admin):
    r = admin.post("/delete_client/1", follow_redirects=True)
    assert r.status_code == 200 and "у него есть прокаты" in r.get_data(as_text=True)
    assert q("SELECT COUNT(*) FROM clients WHERE id = 1")[0][0] == 1


def test_delete_client_without_rentals(admin):
    admin.post("/add_client", data={"fio": "Орлов Павел", "phone": "+7 900 123-45-67"})
    new_id = q("SELECT id FROM clients WHERE fio = 'Орлов Павел'")[0][0]
    admin.post(f"/delete_client/{new_id}")
    assert q("SELECT COUNT(*) FROM clients WHERE id = ?", new_id)[0][0] == 0


# ---------- велосипеды ----------
def test_add_and_delete_bike(admin):
    admin.post("/add_bike", data={"model": "Merida", "bike_type": "Горный", "hourly_price": "320"})
    bike_id = q("SELECT id FROM bikes WHERE model = 'Merida'")[0][0]
    admin.post(f"/delete_bike/{bike_id}")
    assert q("SELECT COUNT(*) FROM bikes WHERE model = 'Merida'")[0][0] == 0


def test_delete_bike_with_history_blocked(admin):
    admin.post("/delete_bike/1")
    assert q("SELECT COUNT(*) FROM bikes WHERE id = 1")[0][0] == 1


def test_add_bike_invalid_price(admin):
    admin.post("/add_bike", data={"model": "Merida", "bike_type": "Горный", "hourly_price": "-1"})
    assert q("SELECT COUNT(*) FROM bikes WHERE model = 'Merida'")[0][0] == 0


# ---------- прокаты ----------
def rental_form(**over):
    form = {"client_id": "2", "bike_id": "3", "start_date": date.today().isoformat(), "hours": "4", "deposit": "1000",
            "comment": "тест"}
    form.update(over)
    return form


def test_rental_created_total_and_bike_status(admin):
    r = admin.post("/add_rental", data=rental_form())
    assert r.status_code == 302
    row = q("SELECT total_sum, status FROM rentals ORDER BY id DESC LIMIT 1")[0]
    assert row[0] == 1200.0 and row[1] == "Активен"          # 300 ₽ x 4 ч, клиент 2 — 1 прокат, скидки нет
    assert q("SELECT status FROM bikes WHERE id = 3")[0][0] == "В прокате"


def test_rental_discount_for_regular_client(admin):
    # у клиента 1 уже 2 прошлых проката
    admin.post("/add_rental", data=rental_form(client_id="1", bike_id="3", hours="2"))   # 2 прошлых проката: скидки нет
    assert q("SELECT total_sum FROM rentals ORDER BY id DESC LIMIT 1")[0][0] == 600.0
    admin.post("/rentals/5/finish")
    admin.post("/add_rental", data=rental_form(client_id="1", bike_id="3", hours="2"))   # 3 прошлых: скидка 5%
    assert q("SELECT total_sum FROM rentals ORDER BY id DESC LIMIT 1")[0][0] == 570.0


def test_rental_busy_bike_rejected(admin):
    before = q("SELECT COUNT(*) FROM rentals")[0][0]
    r = admin.post("/add_rental", data=rental_form(bike_id="2"))          # велосипед 2 уже в прокате
    assert "недоступен" in r.get_data(as_text=True)
    assert q("SELECT COUNT(*) FROM rentals")[0][0] == before


def test_rental_invalid_hours_rejected(admin):
    before = q("SELECT COUNT(*) FROM rentals")[0][0]
    admin.post("/add_rental", data=rental_form(hours="-5"))
    admin.post("/add_rental", data=rental_form(hours="abc"))
    assert q("SELECT COUNT(*) FROM rentals")[0][0] == before


def test_rental_unknown_client_handled(admin):
    r = admin.post("/add_rental", data=rental_form(client_id="999"))
    assert r.status_code == 200 and "нет" in r.get_data(as_text=True)


def test_finish_rental_frees_bike(admin):
    admin.post("/rentals/2/finish")
    assert q("SELECT status FROM rentals WHERE id = 2")[0][0] == "Завершён"
    assert q("SELECT status FROM bikes WHERE id = 2")[0][0] == "Свободен"


def test_finish_twice_message(admin):
    admin.post("/rentals/1/finish")
    r = admin.post("/rentals/1/finish", follow_redirects=True)
    assert "уже завершён" in r.get_data(as_text=True)


def test_delete_active_rental_frees_bike(admin):
    admin.post("/rentals/2/delete")
    assert q("SELECT COUNT(*) FROM rentals WHERE id = 2")[0][0] == 0
    assert q("SELECT status FROM bikes WHERE id = 2")[0][0] == "Свободен"


def test_client_sees_only_own_rentals(user):
    page = user.get("/rentals").get_data(as_text=True)
    assert "Иванов" in page and "Петрова" not in page and "Сидоров" not in page


def test_client_cannot_open_foreign_rental(user):
    assert user.get("/rentals/3").status_code == 403       # прокат клиента №2
    assert user.get("/rentals/2").status_code == 200       # свой


def test_client_rental_forced_to_self(user):
    user.post("/add_rental", data=rental_form(client_id="3"))   # попытка оформить на чужого клиента
    assert q("SELECT client_id FROM rentals ORDER BY id DESC LIMIT 1")[0][0] == 1


# ---------- ошибки и логирование (ЛР 26) ----------
def test_404_page(admin):
    r = admin.get("/rentals/999")
    assert r.status_code == 404 and "не найден" in r.get_data(as_text=True)


def test_db_error_is_logged_and_user_sees_message(admin, monkeypatch, caplog):
    def broken(*args):
        raise sqlite3.OperationalError("database is locked")
    monkeypatch.setattr(db, "add_client", broken)
    with caplog.at_level(logging.ERROR):
        r = admin.post("/add_client", data={"fio": "Орлов Павел", "phone": "+7 900 123-45-67"}, follow_redirects=True)
    assert "Не удалось сохранить" in r.get_data(as_text=True)
    assert "database is locked" in caplog.text


def test_500_handler_shows_friendly_page(admin, monkeypatch):
    def broken():
        raise RuntimeError("boom")
    monkeypatch.setattr(db, "get_stats", broken)
    r = admin.get("/admin")
    assert r.status_code == 500 and "Что-то пошло не так" in r.get_data(as_text=True)
    assert "Traceback" not in r.get_data(as_text=True)


def test_password_not_stored_plain():
    assert all(len(row[0]) == 64 for row in q("SELECT password_hash FROM users"))


# ---------- найдено при интеграционной проверке (ЛР 26) ----------
def test_delete_client_with_account_but_no_rentals(admin):
    """Клиент с учётной записью, но без прокатов, должен удаляться вместе с аккаунтом."""
    admin.post("/register", data={"fio": "Новиков Олег", "phone": "+7 911 000-11-22", "login": "novikov",
                                  "password": "secret1"})
    new_id = q("SELECT id FROM clients WHERE fio = 'Новиков Олег'")[0][0]
    admin.post(f"/delete_client/{new_id}")
    assert q("SELECT COUNT(*) FROM clients WHERE id = ?", new_id)[0][0] == 0
    assert q("SELECT COUNT(*) FROM users WHERE login = 'novikov'")[0][0] == 0


def test_delete_client_with_rentals_keeps_account(admin):
    admin.post("/delete_client/1")
    assert q("SELECT COUNT(*) FROM users WHERE login = 'ivanov'")[0][0] == 1
