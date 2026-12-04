"""Учебный vulnapp, исходное состояние v1. Данные полностью вымышлены."""
import re
import hmac
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from werkzeug.serving import WSGIRequestHandler
from config import APP, LAB_API_TOKEN, STUDENT, VERSION


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("LAB_DB_PATH", str(BASE_DIR / "data" / "users.db")))

app = Flask(__name__)
app.config["LAB_API_TOKEN"] = LAB_API_TOKEN

class LabRequestHandler(WSGIRequestHandler):
    def send_header(self, keyword, value):
        # Не раскрываем версии через HTTP-заголовок Server.
        if keyword.lower() != "server":
            super().send_header(keyword, value)


@app.after_request
def security_headers(response):
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; base-uri 'self'; object-src 'none'; "
        "frame-ancestors 'none'; form-action 'self'"
    )
    response.headers["Cache-Control"] = "no-store"
    return response


def init_db():
    """Создаём только учебную таблицу; существующие записи не удаляем."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS users ("
            "id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL)"
        )
        db.executemany(
            "INSERT OR IGNORE INTO users (id, name, email) VALUES (?, ?, ?)",
            [
                (1, "Alice", "alice@example.test"),
                (2, "Boris", "boris@example.test"),
                (3, "Vera", "vera@example.test"),
            ],
        )
        db.commit()


def service_line():
    return f"STUDENT={STUDENT} APP={APP} VERSION={VERSION}"


@app.get("/")
def index():
    return render_template(
        "index.html", service=service_line(), searched=False, name="", users=[]
    )


@app.get("/health")
def health():
    return service_line() + "\n", 200, {"Content-Type": "text/plain; charset=utf-8"}


@app.get("/search")
def search():
    # ХОРОШО: принимаем ровно одно строковое значение.
    names = request.args.getlist("name")
    name = names[0] if len(names) == 1 else None

    # ХОРОШО: проверяем тип, длину и допустимые символы на сервере.
    if (
        not isinstance(name, str)
        or not 1 <= len(name) <= 40
        or re.fullmatch(r"[A-Za-zА-Яа-яЁё][A-Za-zА-Яа-яЁё -]*", name) is None
    ):
        return jsonify(
            error=(
                "Укажи одно имя длиной от 1 до 40 символов. "
                "Разрешены буквы, пробел и дефис; первый символ — буква."
            ),
            service=service_line(),
        ), 400

    with closing(sqlite3.connect(DB_PATH)) as db:
        db.row_factory = sqlite3.Row
        cursor = db.cursor()

        # ХОРОШО: значение передаётся отдельно от текста SQL.
        cursor.execute(
            "SELECT id, name, email FROM users WHERE name = ?",
            (name,),
        )
        users = cursor.fetchall()

    return render_template(
        "index.html", service=service_line(), searched=True, name=name, users=users
    )

@app.get("/api/check-token")
def check_token():
    """Локальная проверка учебного токена. Само значение в ответ не выводим."""
    supplied = request.headers.get("X-Lab-Token", "")
    expected = app.config["LAB_API_TOKEN"]
    if not hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
        return jsonify(authorized=False, service=service_line()), 401
    return jsonify(authorized=True, service=service_line())


init_db()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=8000,
        debug=False,
        use_reloader=False,
        request_handler=LabRequestHandler,
    )
