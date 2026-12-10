"""模拟游戏服务端（Mock Server）。

只为接口自动化练习：登录、玩家信息、商城、背包、购买、使用道具。
数据落在 SQLite（mock_server/data/game.db），方便测试做「接口 + 数据库」双重校验。

单独启动（方便用 Postman 调试）：
    python mock_server/app.py
"""
import hashlib
import os
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "mock_server" / "data" / "game.db"
SALT = "game-mock-salt"

app = Flask(__name__)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS players (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    nickname TEXT NOT NULL,
    level INTEGER NOT NULL DEFAULT 1,
    exp INTEGER NOT NULL DEFAULT 0,
    gold INTEGER NOT NULL DEFAULT 0,
    diamond INTEGER NOT NULL DEFAULT 0,
    token TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    price INTEGER NOT NULL,
    stock INTEGER NOT NULL,
    effect_type TEXT NOT NULL DEFAULT 'none',
    effect_value INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS bag (
    player_id INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (player_id, item_id)
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_id INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    count INTEGER NOT NULL,
    total_price INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'paid',
    created_at TEXT
);
"""


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def hash_password(password: str) -> str:
    return hashlib.sha256(f"{SALT}{password}".encode("utf-8")).hexdigest()


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=5)
    conn.row_factory = sqlite3.Row
    return conn


def seed(conn: sqlite3.Connection) -> None:
    """灌入固定种子数据：两个玩家、5 个商品、测试玩家背包里 2 种道具。"""
    players = [
        ("tester", "123456", "测试玩家", 1, 0, 10000, 100),
        ("tester2", "123456", "穷鬼玩家", 1, 0, 50, 0),
    ]
    conn.executemany(
        "INSERT INTO players(username, password_hash, nickname, level, exp, gold, diamond, created_at)"
        " VALUES (?,?,?,?,?,?,?,?)",
        [(u, hash_password(p), n, lv, exp, gold, dia, now()) for u, p, n, lv, exp, gold, dia in players],
    )
    items = [
        (1001, "新手铁剑", 500, 10, "none", 0),
        (1002, "生命药水", 100, 100, "none", 0),
        (1003, "经验丹", 2000, 5, "exp", 500),
        (1004, "限定皮肤", 5000, 0, "none", 0),
        (1005, "金币袋", 300, 20, "gold", 200),
    ]
    conn.executemany(
        "INSERT INTO items(id, name, price, stock, effect_type, effect_value) VALUES (?,?,?,?,?,?)",
        items,
    )
    tester_id = conn.execute("SELECT id FROM players WHERE username='tester'").fetchone()["id"]
    conn.executemany(
        "INSERT INTO bag(player_id, item_id, count) VALUES (?,?,?)",
        [(tester_id, 1002, 3), (tester_id, 1003, 1)],
    )
    conn.commit()


def init_db(force: bool = False) -> None:
    """建表；force=True 时清空并重新灌种子数据（测试隔离用）。"""
    conn = connect()
    try:
        if force:
            conn.executescript(
                "DROP TABLE IF EXISTS players;"
                "DROP TABLE IF EXISTS items;"
                "DROP TABLE IF EXISTS bag;"
                "DROP TABLE IF EXISTS orders;"
            )
        conn.executescript(SCHEMA_SQL)
        if conn.execute("SELECT COUNT(*) FROM players").fetchone()[0] == 0:
            seed(conn)
        conn.commit()
    finally:
        conn.close()


def auth_token() -> str:
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        return header[7:].strip()
    return request.headers.get("token", "").strip()


def player_by_token(token: str) -> dict | None:
    if not token:
        return None
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM players WHERE token=?", (token,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def fail(status: int, code: int, msg: str):
    return jsonify(code=code, msg=msg), status


def player_public(row) -> dict:
    return {
        "playerId": row["id"],
        "username": row["username"],
        "nickname": row["nickname"],
        "level": row["level"],
        "exp": row["exp"],
        "gold": row["gold"],
        "diamond": row["diamond"],
    }


@app.get("/api/health")
def health():
    return jsonify(code=0, msg="ok"), 200


@app.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username") or "").strip()
    password = str(data.get("password") or "").strip()
    if not username or not password:
        return fail(400, 1000, "用户名和密码不能为空")

    conn = connect()
    try:
        row = conn.execute("SELECT * FROM players WHERE username=?", (username,)).fetchone()
        if row is None or row["password_hash"] != hash_password(password):
            return fail(401, 1001, "用户名或密码错误")
        token = uuid.uuid4().hex
        conn.execute("UPDATE players SET token=? WHERE id=?", (token, row["id"]))
        conn.commit()
        return jsonify(
            code=0,
            msg="登录成功",
            data={"token": token, "player": player_public(row)},
        ), 200
    finally:
        conn.close()


@app.post("/api/auth/logout")
def logout():
    player = player_by_token(auth_token())
    if player is None:
        return fail(401, 1002, "未登录或 token 无效")
    conn = connect()
    try:
        conn.execute("UPDATE players SET token=NULL WHERE id=?", (player["id"],))
        conn.commit()
    finally:
        conn.close()
    return jsonify(code=0, msg="退出成功"), 200


@app.get("/api/player/profile")
def profile():
    player = player_by_token(auth_token())
    if player is None:
        return fail(401, 1002, "未登录或 token 无效")
    return jsonify(code=0, msg="success", data=player_public(player)), 200


@app.get("/api/shop/items")
def shop_items():
    if player_by_token(auth_token()) is None:
        return fail(401, 1002, "未登录或 token 无效")
    conn = connect()
    try:
        rows = conn.execute("SELECT * FROM items ORDER BY id").fetchall()
    finally:
        conn.close()
    data = [
        {"itemId": r["id"], "name": r["name"], "price": r["price"], "stock": r["stock"]}
        for r in rows
    ]
    return jsonify(code=0, msg="success", data=data), 200


@app.post("/api/shop/buy")
def buy():
    player = player_by_token(auth_token())
    if player is None:
        return fail(401, 1002, "未登录或 token 无效")

    data = request.get_json(silent=True) or {}
    item_id = data.get("itemId")
    count = data.get("count", 1)
    if (
        not isinstance(item_id, int)
        or isinstance(item_id, bool)
        or not isinstance(count, int)
        or isinstance(count, bool)
        or count <= 0
    ):
        return fail(400, 2001, "参数错误：itemId 必须为整数，count 必须为正整数")

    conn = connect()
    try:
        item = conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
        if item is None:
            return fail(404, 2002, "商品不存在")
        if item["stock"] < count:
            return fail(409, 2003, "库存不足")
        total = item["price"] * count
        if player["gold"] < total:
            return fail(400, 2004, "余额不足")

        conn.execute("UPDATE players SET gold = gold - ? WHERE id=?", (total, player["id"]))
        conn.execute("UPDATE items SET stock = stock - ? WHERE id=?", (count, item_id))
        conn.execute(
            "INSERT INTO bag(player_id, item_id, count) VALUES (?,?,?)"
            " ON CONFLICT(player_id, item_id) DO UPDATE SET count = count + excluded.count",
            (player["id"], item_id, count),
        )
        cur = conn.execute(
            "INSERT INTO orders(player_id, item_id, count, total_price, status, created_at)"
            " VALUES (?,?,?,?,?,?)",
            (player["id"], item_id, count, total, "paid", now()),
        )
        conn.commit()
        gold = conn.execute("SELECT gold FROM players WHERE id=?", (player["id"],)).fetchone()["gold"]
        return jsonify(
            code=0,
            msg="购买成功",
            data={"orderId": cur.lastrowid, "totalPrice": total, "gold": gold},
        ), 200
    finally:
        conn.close()


@app.get("/api/bag/items")
def bag_items():
    player = player_by_token(auth_token())
    if player is None:
        return fail(401, 1002, "未登录或 token 无效")
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT b.item_id, i.name, b.count FROM bag b"
            " JOIN items i ON i.id = b.item_id"
            " WHERE b.player_id=? AND b.count > 0 ORDER BY b.item_id",
            (player["id"],),
        ).fetchall()
    finally:
        conn.close()
    data = [{"itemId": r["item_id"], "name": r["name"], "count": r["count"]} for r in rows]
    return jsonify(code=0, msg="success", data=data), 200


@app.post("/api/bag/use")
def bag_use():
    player = player_by_token(auth_token())
    if player is None:
        return fail(401, 1002, "未登录或 token 无效")

    data = request.get_json(silent=True) or {}
    item_id = data.get("itemId")
    if not isinstance(item_id, int) or isinstance(item_id, bool):
        return fail(400, 2001, "参数错误：itemId 必须为整数")

    conn = connect()
    try:
        row = conn.execute(
            "SELECT * FROM bag WHERE player_id=? AND item_id=? AND count > 0",
            (player["id"], item_id),
        ).fetchone()
        if row is None:
            return fail(400, 2005, "背包中没有该道具")

        item = conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
        conn.execute(
            "UPDATE bag SET count = count - 1 WHERE player_id=? AND item_id=?",
            (player["id"], item_id),
        )
        level, exp, gold = player["level"], player["exp"], player["gold"]
        if item["effect_type"] == "exp":
            exp += item["effect_value"]
            while exp >= level * 100:
                exp -= level * 100
                level += 1
        elif item["effect_type"] == "gold":
            gold += item["effect_value"]
        conn.execute(
            "UPDATE players SET level=?, exp=?, gold=? WHERE id=?",
            (level, exp, gold, player["id"]),
        )
        conn.commit()
        return jsonify(
            code=0,
            msg="使用成功",
            data={"effectType": item["effect_type"], "level": level, "exp": exp, "gold": gold},
        ), 200
    finally:
        conn.close()


@app.post("/api/test/reset")
def reset():
    """测试专用：清空并重新灌种子数据，保证每个用例从同一个初始状态开始。"""
    init_db(force=True)
    return jsonify(code=0, msg="测试数据已重置"), 200


if __name__ == "__main__":
    init_db()
    port = int(os.getenv("PORT", "8787"))
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
