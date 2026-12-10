"""SQLite locally; PostgreSQL when DATABASE_URL is configured for deployment."""
import json, os, sqlite3, hashlib, secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + DATABASE_URL[len("postgres://"): ]

class Connection:
    def __init__(self):
        self.is_postgres = bool(DATABASE_URL)
        if self.is_postgres:
            import psycopg
            from psycopg.rows import dict_row
            self.conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)
        else:
            self.conn = sqlite3.connect(database_path(), timeout=15)
            self.conn.row_factory = sqlite3.Row

    def __enter__(self):
        self.conn.__enter__()
        return self

    def __exit__(self, *args):
        return self.conn.__exit__(*args)

    def execute(self, sql, params=()):
        if self.is_postgres:
            sql = sql.replace("?", "%s")
        return self.conn.execute(sql, params)

    def close(self):
        self.conn.close()


def database_path() -> Path:
    configured = os.getenv("GLUCORAG_DB_PATH")
    path = Path(configured).expanduser().resolve() if configured else Path(__file__).resolve().parents[1] / "data" / "glucorag_history.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def connect():
    return Connection()


def _hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 240000).hex()
    return salt, digest


def initialize_database():
    with connect() as c:
        if c.is_postgres:
            c.execute("""CREATE TABLE IF NOT EXISTS users(id BIGSERIAL PRIMARY KEY,email TEXT UNIQUE NOT NULL,password_salt TEXT NOT NULL,password_hash TEXT NOT NULL,created_at TEXT NOT NULL)""")
            c.execute("""CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id BIGINT NOT NULL REFERENCES users(id),created_at TEXT NOT NULL)""")
            c.execute("""CREATE TABLE IF NOT EXISTS prediction_history(id BIGSERIAL PRIMARY KEY,user_id BIGINT NOT NULL DEFAULT 1,created_at TEXT NOT NULL,latest_glucose DOUBLE PRECISION NOT NULL,risk_label TEXT NOT NULL,six_step DOUBLE PRECISION NOT NULL,twelve_step DOUBLE PRECISION NOT NULL,request_json TEXT NOT NULL,response_json TEXT NOT NULL)""")
        else:
            c.execute("""CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,email TEXT UNIQUE NOT NULL,password_salt TEXT NOT NULL,password_hash TEXT NOT NULL,created_at TEXT NOT NULL)""")
            c.execute("""CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL)""")
            c.execute("""CREATE TABLE IF NOT EXISTS prediction_history(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL,latest_glucose REAL NOT NULL,risk_label TEXT NOT NULL,six_step REAL NOT NULL,twelve_step REAL NOT NULL,request_json TEXT NOT NULL,response_json TEXT NOT NULL)""")
            cols = [r["name"] for r in c.execute("PRAGMA table_info(prediction_history)").fetchall()]
            if "user_id" not in cols:
                c.execute("ALTER TABLE prediction_history ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1")
        c.execute("CREATE INDEX IF NOT EXISTS idx_prediction_user_created ON prediction_history(user_id,created_at DESC)")


def create_user(email, password):
    email = email.strip().lower()
    salt, digest = _hash(password)
    try:
        with connect() as c:
            query = "INSERT INTO users(email,password_salt,password_hash,created_at) VALUES(?,?,?,?)"
            if c.is_postgres:
                query += " RETURNING id"
            cur = c.execute(query, (email, salt, digest, datetime.now(timezone.utc).isoformat()))
            user_id = cur.fetchone()["id"] if c.is_postgres else cur.lastrowid
            return {"id": user_id, "email": email}
    except Exception as exc:
        # PostgreSQL unique-constraint violation; SQLite duplicate email.
        if "unique" in str(exc).lower() or "duplicate" in str(exc).lower():
            return None
        raise


def login_user(email, password):
    with connect() as c:
        row = c.execute("SELECT * FROM users WHERE email=?", (email.strip().lower(),)).fetchone()
    if not row:
        return None
    _, digest = _hash(password, row["password_salt"])
    if not secrets.compare_digest(digest, row["password_hash"]):
        return None
    token = secrets.token_urlsafe(36)
    with connect() as c:
        c.execute("INSERT INTO sessions(token,user_id,created_at) VALUES(?,?,?)", (token, row["id"], datetime.now(timezone.utc).isoformat()))
    return {"token": token, "user": {"id": row["id"], "email": row["email"]}}


def user_for_token(token):
    if not token:
        return None
    with connect() as c:
        row = c.execute("SELECT u.id,u.email FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?", (token,)).fetchone()
    return dict(row) if row else None


def delete_session(token):
    with connect() as c:
        c.execute("DELETE FROM sessions WHERE token=?", (token,))


def save_prediction(request_data: dict[str, Any], response_data: dict[str, Any], user_id: int = 1):
    created = datetime.now(timezone.utc).isoformat()
    values = (user_id, created, float(response_data["latest_glucose"]), str(response_data["risk_analysis"]["overall_label"]), float(response_data["predictions"]["six_step"]["glucose_mg_dl"]), float(response_data["predictions"]["twelve_step"]["glucose_mg_dl"]), json.dumps(request_data, default=str), json.dumps(response_data, default=str))
    with connect() as c:
        query = "INSERT INTO prediction_history(user_id,created_at,latest_glucose,risk_label,six_step,twelve_step,request_json,response_json) VALUES(?,?,?,?,?,?,?,?)"
        if c.is_postgres:
            query += " RETURNING id"
        cur = c.execute(query, values)
        record_id = cur.fetchone()["id"] if c.is_postgres else cur.lastrowid
    return {"id": record_id, "created_at": created}


def list_predictions(limit=100, user_id=1):
    with connect() as c:
        rows = c.execute("SELECT id,created_at,latest_glucose,risk_label,six_step,twelve_step FROM prediction_history WHERE user_id=? ORDER BY id DESC LIMIT ?", (user_id, limit)).fetchall()
    return [dict(r) for r in rows]


def get_prediction(record_id, user_id=1):
    with connect() as c:
        row = c.execute("SELECT * FROM prediction_history WHERE id=? AND user_id=?", (record_id, user_id)).fetchone()
    if not row:
        return None
    return {"id": row["id"], "created_at": row["created_at"], "request": json.loads(row["request_json"]), "result": json.loads(row["response_json"])}
