"""Веб-приложение «ВелоГород»: учёт клиентов, велосипедов и прокатов (Flask)."""
import logging
import os
import re
import sqlite3
from datetime import date
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for

import db
import validators

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__,
            template_folder=os.path.join(BASE_DIR, "..", "frontend", "templates"),
            static_folder=os.path.join(BASE_DIR, "..", "frontend", "static"))
app.secret_key = os.environ.get("VELO_SECRET", "dev-secret-change-me")

logging.basicConfig(filename=os.environ.get("VELO_LOG", "app.log"), level=logging.WARNING,
                    format="%(asctime)s %(levelname)s %(message)s", encoding="utf-8")
logging.getLogger("werkzeug").setLevel(logging.WARNING)   # в журнал — только предупреждения и ошибки

LOGIN_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")


# ---------- служебное ----------
def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            return render_template("error.html", code=403, text="Доступ запрещён"), 403
        return view(*args, **kwargs)
    return wrapper


def run_db(action, *args):
    """Вызывает операцию с БД; ошибки логирует. Возвращает (успех, результат)."""
    try:
        return True, action(*args)
    except sqlite3.IntegrityError as exc:
        logging.warning("Нарушение целостности в %s: %s", action.__name__, exc)
        return False, "integrity"
    except Exception as exc:
        logging.error("Ошибка БД в %s: %s", action.__name__, exc)
        return False, "error"


def flash_all(messages, category="error"):
    for message in messages:
        flash(message, category)


@app.context_processor
def inject_user():
    """Передаёт логин и роль во все шаблоны."""
    return {"current_role": session.get("role"), "current_login": session.get("login")}


@app.errorhandler(404)
def not_found(_):
    """Страница ошибки 404."""
    return render_template("error.html", code=404, text="Страница не найдена"), 404


@app.errorhandler(500)
def server_error(exc):
    """Страница ошибки 500 и запись в журнал."""
    logging.error("Необработанная ошибка: %s", exc)
    return render_template("error.html", code=500, text="Что-то пошло не так. Попробуйте позже."), 500


# ---------- вход / регистрация ----------
@app.route("/")
def index():
    """Главная: перенаправляет на прокаты или на вход."""
    return redirect(url_for("rentals_page" if "user_id" in session else "login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    """Вход в систему."""
    if request.method == "POST":
        login_name = request.form.get("login", "").strip()
        ok, row = run_db(db.check_login, login_name, request.form.get("password", ""))
        if ok and row:
            session.clear()
            session.update(user_id=row["id"], role=row["role"], client_id=row["client_id"], login=login_name)
            return redirect(url_for("rentals_page"))
        if ok:
            logging.warning("Неудачная попытка входа: %s", login_name)
        flash("Неверный логин или пароль", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    """Выход из системы."""
    session.clear()
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    """Регистрация клиента с ролью client."""
    if request.method == "POST":
        form = request.form
        errors = validators.validate_client(form.get("fio"), form.get("phone"))
        if not LOGIN_RE.match(form.get("login", "")):
            errors.append("Логин: 3–30 символов, латиница, цифры и _")
        if len(form.get("password", "")) < 6:
            errors.append("Пароль: минимум 6 символов")
        if errors:
            flash_all(errors)
            return render_template("register.html", form=form)
        ok, result = run_db(db.register_client_user, form["login"], form["password"],
                            form["fio"].strip(), form["phone"].strip())
        if ok:
            flash("Регистрация прошла успешно. Войдите в систему.", "ok")
            return redirect(url_for("login"))
        flash("Такой логин уже занят" if result == "integrity" else "Не удалось зарегистрироваться. Попробуйте позже.",
              "error")
        return render_template("register.html", form=form)
    return render_template("register.html", form={})


# ---------- клиенты (администратор) ----------
@app.route("/clients")
@admin_required
def clients_page():
    """Список клиентов (только администратор)."""
    return render_template("clients.html", clients=db.get_clients())


@app.route("/add_client", methods=["GET", "POST"])
@admin_required
def add_client_route():
    """Добавление клиента."""
    if request.method == "POST":
        fio, phone = request.form.get("fio", ""), request.form.get("phone", "")
        errors = validators.validate_client(fio, phone)
        if errors:
            flash_all(errors)
            return render_template("client_form.html", client={"fio": fio, "phone": phone}, title="Добавить клиента")
        ok, _ = run_db(db.add_client, fio.strip(), phone.strip())
        flash("Клиент добавлен" if ok else "Не удалось сохранить. Попробуйте позже.", "ok" if ok else "error")
        return redirect(url_for("clients_page"))
    return render_template("client_form.html", client={"fio": "", "phone": ""}, title="Добавить клиента")


@app.route("/edit_client/<int:client_id>", methods=["GET", "POST"])
@admin_required
def edit_client(client_id):
    """Редактирование клиента."""
    client = db.get_client(client_id)
    if client is None:
        return render_template("error.html", code=404, text="Клиент не найден"), 404
    if request.method == "POST":
        fio, phone = request.form.get("fio", ""), request.form.get("phone", "")
        errors = validators.validate_client(fio, phone)
        if errors:
            flash_all(errors)
            return render_template("client_form.html", client={"fio": fio, "phone": phone},
                                   title="Редактировать клиента")
        ok, _ = run_db(db.update_client, client_id, fio.strip(), phone.strip())
        flash("Изменения сохранены" if ok else "Не удалось сохранить. Попробуйте позже.", "ok" if ok else "error")
        return redirect(url_for("clients_page"))
    return render_template("client_form.html", client=client, title="Редактировать клиента")


@app.route("/delete_client/<int:client_id>", methods=["POST"])
@admin_required
def delete_client_route(client_id):
    """Удаление клиента (если нет прокатов)."""
    ok, deleted = run_db(db.delete_client, client_id)
    if ok and deleted:
        flash("Клиент удалён", "ok")
    elif ok:
        flash("Нельзя удалить клиента: у него есть прокаты", "error")
    else:
        flash("Не удалось удалить. Попробуйте позже.", "error")
    return redirect(url_for("clients_page"))


# ---------- велосипеды ----------
@app.route("/bikes")
@login_required
def bikes_page():
    """Каталог велосипедов."""
    return render_template("bikes.html", bikes=db.get_bikes())


@app.route("/add_bike", methods=["GET", "POST"])
@admin_required
def add_bike_route():
    """Добавление велосипеда."""
    if request.method == "POST":
        form = request.form
        errors = validators.validate_bike(form.get("model"), form.get("bike_type"), form.get("hourly_price", ""))
        if errors:
            flash_all(errors)
            return render_template("bike_form.html", bike=form, title="Добавить велосипед", types=validators.BIKE_TYPES,
                                   statuses=None)
        price = float(form["hourly_price"].replace(",", "."))
        ok, _ = run_db(db.add_bike, form["model"].strip(), form["bike_type"], price)
        flash("Велосипед добавлен" if ok else "Не удалось сохранить. Попробуйте позже.", "ok" if ok else "error")
        return redirect(url_for("bikes_page"))
    return render_template("bike_form.html", bike={}, title="Добавить велосипед", types=validators.BIKE_TYPES,
                           statuses=None)


@app.route("/edit_bike/<int:bike_id>", methods=["GET", "POST"])
@admin_required
def edit_bike(bike_id):
    """Редактирование велосипеда."""
    bike = db.get_bike(bike_id)
    if bike is None:
        return render_template("error.html", code=404, text="Велосипед не найден"), 404
    if request.method == "POST":
        form = request.form
        errors = validators.validate_bike(form.get("model"), form.get("bike_type"), form.get("hourly_price", ""))
        if form.get("status") not in validators.BIKE_STATUSES:
            errors.append("Выберите статус из списка")
        if errors:
            flash_all(errors)
            return render_template("bike_form.html", bike=form, title="Редактировать велосипед",
                                   types=validators.BIKE_TYPES, statuses=validators.BIKE_STATUSES)
        price = float(form["hourly_price"].replace(",", "."))
        ok, _ = run_db(db.update_bike, bike_id, form["model"].strip(), form["bike_type"], price, form["status"])
        flash("Изменения сохранены" if ok else "Не удалось сохранить. Попробуйте позже.", "ok" if ok else "error")
        return redirect(url_for("bikes_page"))
    return render_template("bike_form.html", bike=bike, title="Редактировать велосипед",
                           types=validators.BIKE_TYPES, statuses=validators.BIKE_STATUSES)


@app.route("/delete_bike/<int:bike_id>", methods=["POST"])
@admin_required
def delete_bike_route(bike_id):
    """Удаление велосипеда (если нет истории)."""
    ok, deleted = run_db(db.delete_bike, bike_id)
    if ok and deleted:
        flash("Велосипед удалён", "ok")
    elif ok:
        flash("Нельзя удалить велосипед: он есть в истории прокатов", "error")
    else:
        flash("Не удалось удалить. Попробуйте позже.", "error")
    return redirect(url_for("bikes_page"))


# ---------- прокаты ----------
@app.route("/rentals")
@login_required
def rentals_page():
    """Список прокатов: все — администратору, свои — клиенту."""
    if session["role"] == "admin":
        rentals = db.get_rentals()
    else:
        rentals = db.get_rentals_by_client(session["client_id"])
    return render_template("rentals.html", rentals=rentals)


@app.route("/rentals/<int:rental_id>")
@login_required
def rental_detail(rental_id):
    """Карточка проката (чужие клиенту недоступны)."""
    rental = db.get_rental(rental_id)
    if rental is None:
        return render_template("error.html", code=404, text="Прокат не найден"), 404
    if session["role"] != "admin" and rental["client_id"] != session["client_id"]:
        return render_template("error.html", code=403, text="Доступ запрещён"), 403
    return render_template("rental_detail.html", rental=rental)


def _read_rental_form(is_admin):
    """Данные формы проката; для клиента id подставляется из сессии (чужого выбрать нельзя)."""
    form_data = request.form.to_dict()
    if not is_admin:
        form_data["client_id"] = str(session["client_id"])
    return form_data


def _find_free_bike(form_data):
    """Возвращает (велосипед, None) или (None, текст ошибки)."""
    bike = db.get_bike(int(form_data["bike_id"]))
    if bike is None or bike["status"] != "Свободен":
        return None, "Выбранный велосипед недоступен для проката"
    return bike, None


def _calculate_total(bike, client_id, hours):
    """Скидка клиента (%) и итоговая сумма проката."""
    discount = validators.calculate_discount(db.count_rentals(client_id))
    return discount, round(bike["hourly_price"] * hours * (100 - discount) / 100, 2)


def _create_rental(form_data, bike):
    """Сохраняет прокат. Возвращает (id проката, скидка, сумма, текст ошибки)."""
    client_id, hours = int(form_data["client_id"]), int(form_data["hours"])
    discount, total = _calculate_total(bike, client_id, hours)
    deposit = float(form_data.get("deposit", "0").replace(",", ".") or 0)
    ok, result = run_db(db.add_rental, client_id, bike["id"], form_data["start_date"], hours, deposit,
                        form_data.get("comment", "").strip(), total)
    if ok:
        return result, discount, total, None
    error = ("Клиента с таким номером нет" if result == "integrity"
             else "Не удалось оформить прокат. Попробуйте позже.")
    return None, discount, total, error


@app.route("/add_rental", methods=["GET", "POST"])
@login_required
def add_rental_route():
    """Форма оформления проката (сценарий «Оформить прокат»)."""
    is_admin = session["role"] == "admin"
    form_data = {"start_date": date.today().isoformat(), "hours": "2", "deposit": "0"}
    if request.method == "POST":
        form_data = _read_rental_form(is_admin)
        errors = validators.validate_rental(form_data)
        bike = None
        if not errors:
            bike, bike_error = _find_free_bike(form_data)
            errors = [bike_error] if bike_error else []
        if not errors:
            rental_id, discount, total, error = _create_rental(form_data, bike)
            if rental_id:
                flash(f"Прокат оформлен. Скидка {discount}%, к оплате {total:.2f} ₽", "ok")
                return redirect(url_for("rental_detail", rental_id=rental_id))
            errors = [error]
        flash_all(errors)
    clients = db.get_clients() if is_admin else []
    return render_template("rental_form.html", form=form_data, clients=clients,
                           bikes=db.get_bikes(only_free=True), is_admin=is_admin)


@app.route("/rentals/<int:rental_id>/finish", methods=["POST"])
@admin_required
def finish_rental_route(rental_id):
    """Завершение проката и освобождение велосипеда."""
    ok, done = run_db(db.finish_rental, rental_id)
    if ok and done:
        flash("Прокат завершён, велосипед свободен", "ok")
    elif ok:
        flash("Прокат не найден или уже завершён", "error")
    else:
        flash("Не удалось завершить прокат. Попробуйте позже.", "error")
    return redirect(url_for("rental_detail", rental_id=rental_id) if ok and done else url_for("rentals_page"))


@app.route("/rentals/<int:rental_id>/delete", methods=["POST"])
@admin_required
def delete_rental_route(rental_id):
    """Удаление проката."""
    ok, done = run_db(db.delete_rental, rental_id)
    flash("Прокат удалён" if ok and done else "Не удалось удалить прокат", "ok" if ok and done else "error")
    return redirect(url_for("rentals_page"))


# ---------- панель администратора ----------
@app.route("/admin")
@admin_required
def admin_page():
    """Сводка для администратора."""
    return render_template("admin.html", stats=db.get_stats())


if __name__ == "__main__":
    db.init_db(with_seed=True)
    app.run(debug=False, port=5000)
