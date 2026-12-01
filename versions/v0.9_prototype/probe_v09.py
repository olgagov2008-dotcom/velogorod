"""Реальные проверки прототипа v0.9 (ЛР 14). Результат — JSON с фактическими итогами."""
import json, os, sqlite3, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(tempfile.mkdtemp(), "probe09.db")
sys.path.insert(0, HERE)
os.environ["VELO_DB"] = DB
c0 = sqlite3.connect(DB)
c0.executescript(open(os.path.join(HERE, "schema.sql"), encoding="utf-8").read())
c0.executescript("""INSERT INTO clients (fio, phone) VALUES ('Иванов Иван','+7 900 111-22-33'),('Петрова Анна','+7 900 444-55-66');
INSERT INTO bikes (model,bike_type,hourly_price) VALUES ('Stels Navigator 500','Городской',150),('Cube Reaction','Горный',300);
INSERT INTO rentals (client_id,bike_id,start_date,hours,total_sum,status) VALUES (1,2,'2026-11-25',2,600,'Активен');
UPDATE bikes SET status='В прокате' WHERE id=2;""")
c0.commit(); c0.close()
import proto
proto.app.testing = False          # как в реальной работе: необработанная ошибка -> 500
cl = proto.app.test_client()
def q(sql, *a):
    c = sqlite3.connect(DB); r = c.execute(sql, a).fetchall(); c.close(); return r
res = {}
r = cl.post("/add_client", data={"fio": "Сидоров Пётр", "phone": "+7 900 777-88-99"})
res["FT1"] = (r.status_code, q("SELECT COUNT(*) FROM clients WHERE fio='Сидоров Пётр'")[0][0])
r = cl.post("/add_client", data={"fio": "", "phone": "+7 900 000-00-00"})
res["FT2"] = (r.status_code, q("SELECT COUNT(*) FROM clients WHERE fio=''")[0][0])
r = cl.post("/add_client", data={"fio": "Тест Тестов", "phone": "abc"})
res["FT3"] = (r.status_code, q("SELECT COUNT(*) FROM clients WHERE phone='abc'")[0][0])
r = cl.post("/add_rental", data={"client_id": "2", "bike_id": "1", "hours": "3"})
res["FT4"] = (r.status_code, q("SELECT total_sum FROM rentals WHERE client_id=2")[0][0], q("SELECT status FROM bikes WHERE id=1")[0][0])
r = cl.post("/add_rental", data={"client_id": "2", "bike_id": "1", "hours": "-5"})
res["FT5"] = (r.status_code, q("SELECT total_sum FROM rentals WHERE hours=-5")[0][0] if q("SELECT COUNT(*) FROM rentals WHERE hours=-5")[0][0] else None)
r = cl.post("/add_rental", data={"client_id": "1", "bike_id": "2", "hours": "1"})   # велосипед 2 уже в прокате
res["FT6"] = (r.status_code, q("SELECT COUNT(*) FROM rentals WHERE bike_id=2 AND status='Активен'")[0][0])
r = cl.post("/add_rental", data={"client_id": "1", "bike_id": "1", "hours": "abc"})
res["FT7"] = (r.status_code,)
r = cl.post("/delete_client/1")
res["FT8"] = (r.status_code, q("SELECT COUNT(*) FROM clients WHERE id=1")[0][0])
r = cl.post("/add_rental", data={"client_id": "999", "bike_id": "1", "hours": "2"})
res["FT9"] = (r.status_code,)
res["html_has_viewport"] = "viewport" in cl.get("/").get_data(as_text=True)
res["html_has_confirm"] = "confirm" in cl.get("/").get_data(as_text=True)
res["html_has_nav"] = "<nav" in cl.get("/").get_data(as_text=True)
print(json.dumps(res, ensure_ascii=False, indent=1))
