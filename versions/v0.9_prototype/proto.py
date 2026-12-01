"""Прототип v0.9 «ВелоГород»: клиенты и прокаты без проверок, авторизации и обработки ошибок."""
import os
import sqlite3

from flask import Flask, redirect, render_template_string, request

app = Flask(__name__)


def conn():
    c = sqlite3.connect(os.environ.get("VELO_DB", "proto.db"))
    c.execute("PRAGMA foreign_keys = ON")
    return c


PAGE = """<html><head><meta charset="utf-8"><title>Велопрокат</title></head><body>
<h2>Клиенты</h2>
<table border="1"><tr><th>ID</th><th>ФИО</th><th>Телефон</th><th>Удалить</th></tr>
{% for c in clients %}<tr><td>{{c[0]}}</td><td>{{c[1]}}</td><td>{{c[2]}}</td>
<td><form method="POST" action="/delete_client/{{c[0]}}"><button>X</button></form></td></tr>{% endfor %}</table>
<form method="POST" action="/add_client"><input name="fio" placeholder="ФИО"><input name="phone" placeholder="Телефон">
<button>Добавить</button></form>
<h2>Прокаты</h2>
<table border="1"><tr><th>№</th><th>Клиент</th><th>Велосипед</th><th>Дата</th><th>Часов</th><th>Залог</th><th>Статус</th><th>Сумма</th></tr>
{% for r in rentals %}<tr><td>{{r[0]}}</td><td>{{r[1]}}</td><td>{{r[2]}}</td><td>{{r[3]}}</td><td>{{r[4]}}</td><td>{{r[5]}}</td>
<td>{{r[6]}}</td><td>{{r[7]}}</td></tr>{% endfor %}</table>
<form method="POST" action="/add_rental"><input name="client_id" placeholder="ID клиента"><input name="bike_id" placeholder="ID велосипеда">
<input name="hours" placeholder="Часов"><button>Оформить</button></form>
</body></html>"""


@app.route("/")
def index():
    c = conn()
    clients = c.execute("SELECT id, fio, phone FROM clients").fetchall()
    rentals = c.execute("SELECT rentals.id, clients.fio, bikes.model, start_date, hours, deposit, rentals.status, total_sum "
                        "FROM rentals JOIN clients ON clients.id = client_id JOIN bikes ON bikes.id = bike_id").fetchall()
    c.close()
    return render_template_string(PAGE, clients=clients, rentals=rentals)


@app.route("/add_client", methods=["POST"])
def add_client():
    c = conn()
    c.execute("INSERT INTO clients (fio, phone) VALUES (?, ?)", (request.form["fio"], request.form["phone"]))
    c.commit()
    c.close()
    return redirect("/")


@app.route("/delete_client/<int:cid>", methods=["POST"])
def delete_client(cid):
    c = conn()
    c.execute("DELETE FROM clients WHERE id = ?", (cid,))
    c.commit()
    c.close()
    return redirect("/")


@app.route("/add_rental", methods=["POST"])
def add_rental():
    c = conn()
    price = c.execute("SELECT hourly_price FROM bikes WHERE id = ?", (request.form["bike_id"],)).fetchone()[0]
    hours = int(request.form["hours"])
    c.execute("INSERT INTO rentals (client_id, bike_id, start_date, hours, total_sum) VALUES (?, ?, date('now'), ?, ?)",
              (request.form["client_id"], request.form["bike_id"], hours, price * hours))
    c.execute("UPDATE bikes SET status = 'В прокате' WHERE id = ?", (request.form["bike_id"],))
    c.commit()
    c.close()
    return redirect("/")
