"""Проверка данных форм и расчёт скидки."""
import re
from datetime import date, datetime, timedelta

BIKE_TYPES = ["Городской", "Горный", "Шоссейный", "Электро", "Детский"]
BIKE_STATUSES = ["Свободен", "В прокате", "На обслуживании"]
PHONE_RE = re.compile(r"^\+?[0-9\s\-()]{10,18}$")


def calculate_discount(rentals_count):
    """Скидка (в %) зависит от числа прошлых прокатов клиента."""
    if rentals_count < 0:
        raise ValueError("Число прокатов не может быть отрицательным")
    if rentals_count < 3:
        return 0
    elif rentals_count < 10:
        return 5
    else:
        return 10


# def calculate_discount_old(n):
#     if n > 10:
#         return 10
#     if n > 3:
#         return 5
#     return 0
#     # старый вариант, граничные значения считались неверно


def validate_client(fio, phone):
    errors = []
    fio = (fio or "").strip()
    phone = (phone or "").strip()
    if len(fio) < 2 or len(fio) > 100 or fio.isdigit():
        errors.append("ФИО: от 2 до 100 символов, не только цифры")
    if not PHONE_RE.match(phone):
        errors.append("Телефон: 10–18 символов, только цифры, пробелы, +, -, скобки")
    return errors


def validate_bike(model, bike_type, price):
    errors = []
    if not (model or "").strip():
        errors.append("Укажите модель велосипеда")
    if bike_type not in BIKE_TYPES:
        errors.append("Выберите тип велосипеда из списка")
    try:
        if float(str(price).replace(",", ".")) <= 0:
            errors.append("Цена за час должна быть больше нуля")
    except ValueError:
        errors.append("Цена за час должна быть числом")
    return errors


def validate_rental(form):
    """Проверка формы оформления проката. Возвращает список ошибок (пустой — всё верно)."""
    errors = []
    client_id = form.get("client_id", "")
    if not str(client_id).isdigit():
        errors.append("Выберите клиента")
    bike_id = form.get("bike_id", "")
    if not str(bike_id).isdigit():
        errors.append("Выберите велосипед")
    tmp = form.get("hours", "").strip()
    if tmp == "":
        errors.append("Укажите срок проката в часах")
    else:
        if not tmp.isdigit():
            errors.append("Срок проката — целое число часов")
        else:
            if int(tmp) < 1 or int(tmp) > 72:
                errors.append("Срок проката — от 1 до 72 часов")
    date_str = form.get("start_date", "").strip()
    if not date_str:
        errors.append("Укажите дату начала проката")
    else:
        try:
            d = datetime.strptime(date_str, "%Y-%m-%d").date()
            if d < date.today() - timedelta(days=30):
                errors.append("Дата начала не может быть раньше чем 30 дней назад")
            elif d > date.today() + timedelta(days=30):
                errors.append("Дата начала не может быть позже чем через 30 дней")
        except ValueError:
            errors.append("Дата должна быть в формате ГГГГ-ММ-ДД")
    data1 = form.get("deposit", "0").strip()
    if data1 == "":
        data1 = "0"
    try:
        dep = float(data1.replace(",", "."))
        if dep < 0:
            errors.append("Залог не может быть отрицательным")
        elif dep > 10000:
            errors.append("Залог не может превышать 10 000 ₽ — для более дорогих велосипедов обратитесь к администратору")
    except ValueError:
        errors.append("Залог должен быть числом")
    comment = form.get("comment", "")
    if len(comment) > 200:
        errors.append("Комментарий длиннее 200 символов")
    return errors
