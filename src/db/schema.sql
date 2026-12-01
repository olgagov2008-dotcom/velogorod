-- Схема БД велопроката «ВелоГород» (SQLite)
CREATE TABLE IF NOT EXISTS clients (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    fio   TEXT NOT NULL,
    phone TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bikes (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    model        TEXT NOT NULL,
    bike_type    TEXT NOT NULL,
    hourly_price REAL NOT NULL,
    status       TEXT NOT NULL DEFAULT 'Свободен'
);

CREATE TABLE IF NOT EXISTS rentals (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id  INTEGER NOT NULL,
    bike_id    INTEGER NOT NULL,
    start_date TEXT NOT NULL,
    hours      INTEGER NOT NULL,
    deposit    REAL NOT NULL DEFAULT 0,
    status     TEXT NOT NULL DEFAULT 'Активен',
    comment    TEXT DEFAULT '',
    total_sum  REAL NOT NULL DEFAULT 0,
    FOREIGN KEY (client_id) REFERENCES clients(id),
    FOREIGN KEY (bike_id)   REFERENCES bikes(id)
);

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    login         TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL,
    client_id     INTEGER,
    FOREIGN KEY (client_id) REFERENCES clients(id)
);
