from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time


ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "static"
DB_PATH = Path(os.environ.get("NAV_DB_PATH", ROOT / "nav.db"))
HOST = os.environ.get("NAV_SITE_HOST", "127.0.0.1")
PORT = int(os.environ.get("NAV_SITE_PORT", "18080"))
ADMIN_USER = os.environ.get("NAV_ADMIN_USER", "admin")
ADMIN_PASSWORD_HASH = hashlib.sha256(
    os.environ.get("NAV_ADMIN_PASSWORD", "admin123").encode("utf-8")
).hexdigest()
SESSION_COOKIE = "nav_session"
SESSION_TTL_SECONDS = 8 * 60 * 60
SESSIONS = {}


SCHEMA = """
CREATE TABLE IF NOT EXISTS systems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    icon TEXT NOT NULL DEFAULT 'grid',
    category TEXT NOT NULL DEFAULT '常用系统',
    description TEXT DEFAULT '',
    tag TEXT DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 100,
    enabled INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    sort_order INTEGER NOT NULL DEFAULT 100
);

CREATE TABLE IF NOT EXISTS app_config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


SEED_DATA = [
    ("统一门户", "https://example.com/portal", "layout-dashboard", "办公协同", "组织应用与消息中心", "常用", 10),
    ("OA 审批", "https://example.com/oa", "clipboard-check", "办公协同", "流程、请假、报销审批", "流程", 20),
    ("数据看板", "https://example.com/bi", "chart-column", "数据平台", "经营指标与专题分析", "BI", 30),
    ("客户系统", "https://example.com/crm", "users", "业务系统", "客户、商机与跟进记录", "CRM", 40),
    ("运维平台", "https://example.com/ops", "terminal", "技术支撑", "发布、监控与告警处理", "运维", 50),
    ("知识库", "https://example.com/wiki", "book-open", "办公协同", "制度文档与项目资料", "文档", 60),
]


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.executescript(SCHEMA)
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(systems)").fetchall()}
        if "tag" not in columns:
            conn.execute("ALTER TABLE systems ADD COLUMN tag TEXT DEFAULT ''")
        count = conn.execute("SELECT COUNT(*) FROM systems").fetchone()[0]
        if count == 0:
            conn.executemany(
                """
                INSERT INTO systems
                    (name, url, icon, category, description, tag, sort_order)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                SEED_DATA,
            )
        config_count = conn.execute("SELECT COUNT(*) FROM app_config WHERE key = 'site_title'").fetchone()[0]
        if config_count == 0:
            conn.execute(
                "INSERT INTO app_config (key, value) VALUES ('site_title', '系统导航')"
            )
        icon_count = conn.execute("SELECT COUNT(*) FROM app_config WHERE key = 'site_icon'").fetchone()[0]
        if icon_count == 0:
            conn.execute(
                "INSERT INTO app_config (key, value) VALUES ('site_icon', 'layout-dashboard')"
            )
        category_count = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
        if category_count == 0:
            rows = conn.execute(
                """
                SELECT category, MIN(sort_order) AS sort_order
                FROM systems
                GROUP BY category
                ORDER BY sort_order, category COLLATE NOCASE
                """
            ).fetchall()
            conn.executemany(
                "INSERT OR IGNORE INTO categories (name, sort_order) VALUES (?, ?)",
                [(row["category"], row["sort_order"] or 100) for row in rows],
            )


def parse_system_id(path):
    prefix = "/api/systems/"
    if not path.startswith(prefix):
        return None
    try:
        return int(path.removeprefix(prefix))
    except ValueError:
        return None


def parse_category_id(path):
    prefix = "/api/admin/categories/"
    if not path.startswith(prefix):
        return None
    try:
        return int(path.removeprefix(prefix))
    except ValueError:
        return None


def prune_sessions():
    now = time.time()
    expired = [token for token, item in SESSIONS.items() if item["expires_at"] <= now]
    for token in expired:
        SESSIONS.pop(token, None)


class NavHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/config":
            self.send_public_config()
            return
        if parsed.path == "/api/systems":
            self.send_systems()
            return
        if parsed.path == "/api/auth/me":
            self.send_auth_state()
            return
        if parsed.path == "/api/admin/systems":
            if not self.require_auth():
                return
            self.send_admin_systems()
            return
        if parsed.path == "/api/admin/categories":
            if not self.require_auth():
                return
            self.send_categories()
            return
        if parsed.path == "/api/admin/config":
            if not self.require_auth():
                return
            self.send_admin_config()
            return
        if parsed.path == "/admin":
            if not self.ensure_page_auth():
                return
            self.path = "/admin.html"
            super().do_GET()
            return
        if parsed.path == "/admin.html":
            if not self.ensure_page_auth():
                return
        if parsed.path == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/auth/login":
            self.login()
            return
        if parsed.path == "/api/auth/logout":
            self.logout()
            return
        if parsed.path == "/api/systems":
            if not self.require_auth():
                return
            self.create_system()
            return
        if parsed.path == "/api/admin/categories":
            if not self.require_auth():
                return
            self.create_category()
            return
        self.send_error(404)

    def do_PUT(self):
        parsed = urlparse(self.path)
        system_id = parse_system_id(parsed.path)
        if system_id is not None:
            if not self.require_auth():
                return
            self.update_system(system_id)
            return
        category_id = parse_category_id(parsed.path)
        if category_id is not None:
            if not self.require_auth():
                return
            self.update_category(category_id)
            return
        if parsed.path == "/api/admin/config":
            if not self.require_auth():
                return
            self.update_admin_config()
            return
        self.send_error(404)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        system_id = parse_system_id(parsed.path)
        if system_id is not None:
            if not self.require_auth():
                return
            self.delete_system(system_id)
            return
        category_id = parse_category_id(parsed.path)
        if category_id is not None:
            if not self.require_auth():
                return
            self.delete_category(category_id)
            return
        self.send_error(404)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def redirect(self, location):
        self.send_response(302)
        self.send_header("Location", location)
        self.end_headers()

    def get_cookie(self, name):
        cookies = self.headers.get("Cookie", "")
        for item in cookies.split(";"):
            if "=" not in item:
                continue
            key, value = item.strip().split("=", 1)
            if key == name:
                return value
        return ""

    def is_authenticated(self):
        prune_sessions()
        token = self.get_cookie(SESSION_COOKIE)
        session = SESSIONS.get(token)
        if not session:
            return False
        if session["expires_at"] <= time.time():
            SESSIONS.pop(token, None)
            return False
        return True

    def require_auth(self):
        if self.is_authenticated():
            return True
        self.send_json({"error": "未登录或登录已过期"}, 401)
        return False

    def ensure_page_auth(self):
        if self.is_authenticated():
            return True
        self.redirect("/login.html")
        return False

    def login(self):
        try:
            data = self.read_json()
        except json.JSONDecodeError as exc:
            self.send_json({"error": str(exc)}, 400)
            return

        username = str(data.get("username", "")).strip()
        password_hash = hashlib.sha256(str(data.get("password", "")).encode("utf-8")).hexdigest()
        valid_user = hmac.compare_digest(username, ADMIN_USER)
        valid_password = hmac.compare_digest(password_hash, ADMIN_PASSWORD_HASH)
        if not (valid_user and valid_password):
            self.send_json({"error": "账号或密码错误"}, 401)
            return

        token = secrets.token_urlsafe(32)
        SESSIONS[token] = {"username": username, "expires_at": time.time() + SESSION_TTL_SECONDS}
        body = json.dumps({"ok": True, "username": username}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header(
            "Set-Cookie",
            f"{SESSION_COOKIE}={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age={SESSION_TTL_SECONDS}",
        )
        self.end_headers()
        self.wfile.write(body)

    def logout(self):
        token = self.get_cookie(SESSION_COOKIE)
        if token:
            SESSIONS.pop(token, None)
        body = json.dumps({"ok": True}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Set-Cookie", f"{SESSION_COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0")
        self.end_headers()
        self.wfile.write(body)

    def send_auth_state(self):
        self.send_json({"authenticated": self.is_authenticated(), "username": ADMIN_USER})

    def read_config_value(self, conn, key, default):
        row = conn.execute(
            "SELECT value FROM app_config WHERE key = ?",
            (key,),
        ).fetchone()
        return row["value"] if row else default

    def normalize_category(self, data):
        name = str(data.get("name", "")).strip()
        if not name:
            raise ValueError("分组名称不能为空")
        return {
            "name": name,
            "sort_order": int(data.get("sort_order") or 100),
        }

    def normalize_system(self, data):
        name = str(data.get("name", "")).strip()
        url = str(data.get("url", "")).strip()
        if not name:
            raise ValueError("系统名称不能为空")
        if not url:
            raise ValueError("系统入口地址不能为空")
        return {
            "name": name,
            "url": url,
            "icon": str(data.get("icon", "grid")).strip() or "grid",
            "category": str(data.get("category", "常用系统")).strip() or "常用系统",
            "description": str(data.get("description", "")).strip(),
            "tag": str(data.get("tag", "")).strip(),
            "sort_order": int(data.get("sort_order") or 100),
            "enabled": 1,
        }

    def send_public_config(self):
        try:
            with get_connection() as conn:
                categories = conn.execute(
                    """
                    SELECT id, name, sort_order
                    FROM categories
                    ORDER BY sort_order, name COLLATE NOCASE
                    """
                ).fetchall()
                payload = {
                    "site_title": self.read_config_value(conn, "site_title", "系统导航"),
                    "site_icon": self.read_config_value(conn, "site_icon", "layout-dashboard"),
                    "categories": [dict(row) for row in categories],
                }
        except sqlite3.Error as exc:
            self.send_json({"error": f"读取配置失败：{exc}"}, 500)
            return
        self.send_json(payload)

    def send_admin_config(self):
        self.send_public_config()

    def update_admin_config(self):
        try:
            data = self.read_json()
            site_title = str(data.get("site_title", "")).strip()
            site_icon = str(data.get("site_icon", "layout-dashboard")).strip() or "layout-dashboard"
            if not site_title:
                raise ValueError("前台导航名称不能为空")
            with get_connection() as conn:
                conn.executemany(
                    """
                    INSERT INTO app_config (key, value)
                    VALUES (?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value
                    """,
                    [("site_title", site_title), ("site_icon", site_icon)],
                )
            self.send_json({"site_title": site_title, "site_icon": site_icon})
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_json({"error": str(exc)}, 400)
        except sqlite3.Error as exc:
            self.send_json({"error": f"保存配置失败：{exc}"}, 500)

    def send_systems(self):
        try:
            with get_connection() as conn:
                rows = conn.execute(
                    """
                    SELECT id, name, url, icon, category, description, tag, sort_order
                    FROM systems
                    WHERE enabled = 1
                    ORDER BY sort_order, name COLLATE NOCASE
                    """
                ).fetchall()
            payload = {"systems": [dict(row) for row in rows]}
        except sqlite3.Error as exc:
            self.send_json({"error": f"读取数据库失败：{exc}"}, 500)
            return

        self.send_json(payload)

    def send_admin_systems(self):
        try:
            with get_connection() as conn:
                rows = conn.execute(
                    """
                    SELECT id, name, url, icon, category, description, tag, sort_order
                    FROM systems
                    ORDER BY sort_order, category COLLATE NOCASE, name COLLATE NOCASE
                    """
                ).fetchall()
        except sqlite3.Error as exc:
            self.send_json({"error": f"读取数据库失败：{exc}"}, 500)
            return

        self.send_json({"systems": [dict(row) for row in rows]})

    def send_categories(self):
        try:
            with get_connection() as conn:
                rows = conn.execute(
                    """
                    SELECT id, name, sort_order
                    FROM categories
                    ORDER BY sort_order, name COLLATE NOCASE
                    """
                ).fetchall()
            self.send_json({"categories": [dict(row) for row in rows]})
        except sqlite3.Error as exc:
            self.send_json({"error": f"读取分组失败：{exc}"}, 500)

    def create_category(self):
        try:
            item = self.normalize_category(self.read_json())
            with get_connection() as conn:
                cursor = conn.execute(
                    "INSERT INTO categories (name, sort_order) VALUES (:name, :sort_order)",
                    item,
                )
            self.send_json({"id": cursor.lastrowid, **item}, 201)
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_json({"error": str(exc)}, 400)
        except sqlite3.IntegrityError:
            self.send_json({"error": "分组名称已存在"}, 400)
        except sqlite3.Error as exc:
            self.send_json({"error": f"保存分组失败：{exc}"}, 500)

    def update_category(self, category_id):
        try:
            item = self.normalize_category(self.read_json())
            with get_connection() as conn:
                old = conn.execute("SELECT name FROM categories WHERE id = ?", (category_id,)).fetchone()
                if not old:
                    self.send_json({"error": "分组不存在"}, 404)
                    return
                conn.execute(
                    "UPDATE categories SET name = :name, sort_order = :sort_order WHERE id = :id",
                    {"id": category_id, **item},
                )
                if old["name"] != item["name"]:
                    conn.execute(
                        "UPDATE systems SET category = ? WHERE category = ?",
                        (item["name"], old["name"]),
                    )
            self.send_json({"id": category_id, **item})
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_json({"error": str(exc)}, 400)
        except sqlite3.IntegrityError:
            self.send_json({"error": "分组名称已存在"}, 400)
        except sqlite3.Error as exc:
            self.send_json({"error": f"保存分组失败：{exc}"}, 500)

    def delete_category(self, category_id):
        try:
            with get_connection() as conn:
                row = conn.execute("SELECT name FROM categories WHERE id = ?", (category_id,)).fetchone()
                if not row:
                    self.send_json({"error": "分组不存在"}, 404)
                    return
                used = conn.execute(
                    "SELECT COUNT(*) FROM systems WHERE category = ?",
                    (row["name"],),
                ).fetchone()[0]
                if used:
                    self.send_json({"error": "该分组下还有系统入口，不能删除"}, 400)
                    return
                conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
            self.send_json({"ok": True})
        except sqlite3.Error as exc:
            self.send_json({"error": f"删除分组失败：{exc}"}, 500)

    def create_system(self):
        try:
            item = self.normalize_system(self.read_json())
            with get_connection() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO systems
                        (name, url, icon, category, description, tag, sort_order, enabled)
                    VALUES
                        (:name, :url, :icon, :category, :description, :tag, :sort_order, :enabled)
                    """,
                    item,
                )
            self.send_json({"id": cursor.lastrowid, **item}, 201)
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_json({"error": str(exc)}, 400)
        except sqlite3.Error as exc:
            self.send_json({"error": f"保存数据库失败：{exc}"}, 500)

    def update_system(self, system_id):
        try:
            item = self.normalize_system(self.read_json())
            with get_connection() as conn:
                cursor = conn.execute(
                    """
                    UPDATE systems
                    SET name = :name,
                        url = :url,
                        icon = :icon,
                        category = :category,
                        description = :description,
                        tag = :tag,
                        sort_order = :sort_order,
                        enabled = :enabled
                    WHERE id = :id
                    """,
                    {"id": system_id, **item},
                )
            if cursor.rowcount == 0:
                self.send_json({"error": "系统入口不存在"}, 404)
                return
            self.send_json({"id": system_id, **item})
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_json({"error": str(exc)}, 400)
        except sqlite3.Error as exc:
            self.send_json({"error": f"保存数据库失败：{exc}"}, 500)

    def delete_system(self, system_id):
        try:
            with get_connection() as conn:
                cursor = conn.execute("DELETE FROM systems WHERE id = ?", (system_id,))
            if cursor.rowcount == 0:
                self.send_json({"error": "系统入口不存在"}, 404)
                return
            self.send_json({"ok": True})
        except sqlite3.Error as exc:
            self.send_json({"error": f"删除数据库记录失败：{exc}"}, 500)


def main():
    init_database()
    server = ThreadingHTTPServer((HOST, PORT), NavHandler)
    print(f"导航站已启动：http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    main()
