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


def validate_client(fio, phone):
    """Проверка ФИО и телефона клиента."""
    errors = []
    fio = (fio or "").strip()
    phone = (phone or "").strip()
    if len(fio) < 2 or len(fio) > 100 or fio.isdigit():
        errors.append("ФИО: от 2 до 100 символов, не только цифры")
    if not PHONE_RE.match(phone):
        errors.append("Телефон: 10–18 символов, только цифры, пробелы, +, -, скобки")
    return errors


def validate_bike(model, bike_type, price):
    """Проверка формы велосипеда: модель, тип из списка, цена больше нуля."""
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


# Ограничения на форму проката
MAX_DEPOSIT = 10000
RENTAL_DATE_RANGE_DAYS = 30


def _check_client(form):
    """Клиент выбран и это число (id)."""
    if not str(form.get("client_id", "")).isdigit():
        return "Выберите клиента"
    return None


def _check_bike(form):
    """Велосипед выбран и это число (id)."""
    if not str(form.get("bike_id", "")).isdigit():
        return "Выберите велосипед"
    return None


def _check_hours(form):
    """Срок проката: целое число часов от 1 до 72."""
    hours_text = form.get("hours", "").strip()
    if hours_text == "":
        return "Укажите срок проката в часах"
    if not hours_text.isdigit():
        return "Срок проката — целое число часов"
    if not 1 <= int(hours_text) <= 72:
        return "Срок проката — от 1 до 72 часов"
    return None


def _check_start_date(form):
    """Дата в формате ГГГГ-ММ-ДД и в пределах ±30 дней от сегодня."""
    date_text = form.get("start_date", "").strip()
    if not date_text:
        return "Укажите дату начала проката"
    try:
        start = datetime.strptime(date_text, "%Y-%m-%d").date()
    except ValueError:
        return "Дата должна быть в формате ГГГГ-ММ-ДД"
    limit = timedelta(days=RENTAL_DATE_RANGE_DAYS)
    if start < date.today() - limit:
        return "Дата начала не может быть раньше чем 30 дней назад"
    if start > date.today() + limit:
        return "Дата начала не может быть позже чем через 30 дней"
    return None


def _check_deposit(form):
    """Залог: число от 0 до MAX_DEPOSIT (запятая допустима)."""
    deposit_text = form.get("deposit", "0").strip() or "0"
    try:
        deposit = float(deposit_text.replace(",", "."))
    except ValueError:
        return "Залог должен быть числом"
    if deposit < 0:
        return "Залог не может быть отрицательным"
    if deposit > MAX_DEPOSIT:
        return "Залог не может превышать 10 000 ₽ (для дорогих велосипедов обратитесь к администратору)"
    return None


def _check_comment(form):
    """Комментарий не длиннее 200 символов."""
    if len(form.get("comment", "")) > 200:
        return "Комментарий длиннее 200 символов"
    return None


# Порядок проверок = порядок сообщений об ошибках для пользователя
RENTAL_CHECKS = (_check_client, _check_bike, _check_hours, _check_start_date, _check_deposit, _check_comment)


def validate_rental(form):
    """Проверка формы оформления проката. Возвращает список ошибок (пустой — всё верно)."""
    errors = []
    for check in RENTAL_CHECKS:
        error = check(form)
        if error:
            errors.append(error)
    return errors
