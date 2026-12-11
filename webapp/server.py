import hashlib
import hmac
import json
import os
import random
import sqlite3
import time
from pathlib import Path
from urllib.parse import parse_qsl

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR.parent / "ogalar_stars.db"
BOT_TOKEN = (os.getenv("TELEGRAM_BOT_TOKEN", "").strip() or os.getenv("BOT_TOKEN", "").strip())
ADMIN_IDS = {7922383397}
ADMIN_IDS.update(int(v.strip()) for v in os.getenv("ADMIN_IDS", "").split(",") if v.strip().isdigit())

app = FastAPI(title="OG'ALAR STARS Mini App")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


def db():
    conn = sqlite3.connect(DB_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS balances (
            user_id INTEGER PRIMARY KEY, coins INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS giveaways (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '', prize TEXT NOT NULL,
            ends_at TEXT, active INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS giveaway_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT, giveaway_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(giveaway_id,user_id)
        );
        CREATE TABLE IF NOT EXISTS cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            cost INTEGER NOT NULL, reward_min INTEGER NOT NULL,
            reward_max INTEGER NOT NULL, active INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS game_claims (
            user_id INTEGER NOT NULL, claim_date TEXT NOT NULL,
            reward INTEGER NOT NULL, PRIMARY KEY(user_id,claim_date)
        );
        CREATE TABLE IF NOT EXISTS rewards (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            title TEXT NOT NULL, details TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'received',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS player_progress (
            user_id INTEGER PRIMARY KEY, xp INTEGER NOT NULL DEFAULT 0,
            energy INTEGER NOT NULL DEFAULT 100, energy_updated REAL NOT NULL DEFAULT 0
        );
        """)
        if con.execute("SELECT COUNT(*) FROM cases").fetchone()[0] == 0:
            con.executemany(
                "INSERT INTO cases(title,cost,reward_min,reward_max) VALUES(?,?,?,?)",
                [("Starter Case", 25, 0, 40), ("Gold Case", 75, 20, 120), ("Elite Case", 150, 50, 250)]
            )


def telegram_user(init_data: str):
    if not BOT_TOKEN or not init_data:
        raise HTTPException(401, "Telegram sessiyasi topilmadi. Bot ichidan qayta och.")
    values = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = values.pop("hash", None)
    if not received_hash:
        raise HTTPException(401, "Telegram imzosi noto'g'ri.")
    data_check = "\n".join(f"{k}={v}" for k, v in sorted(values.items()))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    calculated = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated, received_hash):
        raise HTTPException(401, "Telegram sessiyasi tasdiqlanmadi.")
    if int(time.time()) - int(values.get("auth_date", "0")) > 86400:
        raise HTTPException(401, "Sessiya eskirgan. Mini App'ni qayta och.")
    try:
        user = json.loads(values["user"])
        user_id = int(user["id"])
    except Exception:
        raise HTTPException(401, "Foydalanuvchi ma'lumoti topilmadi.")
    with db() as con:
        registered = con.execute("SELECT 1 FROM users WHERE user_id=?", (user_id,)).fetchone()
        if not registered:
            raise HTTPException(403, "Avval botda /start bosib telefon raqamingni tasdiqla.")
        con.execute("INSERT OR IGNORE INTO balances(user_id,coins) VALUES(?,0)", (user_id,))
        con.execute("INSERT OR IGNORE INTO player_progress(user_id,energy,energy_updated) VALUES(?,100,?)", (user_id,time.time()))
    return user_id, user


def auth(authorization: str | None):
    if not authorization or not authorization.startswith("tma "):
        raise HTTPException(401, "Telegram sessiyasi yuborilmadi.")
    return telegram_user(authorization[4:])


class JoinBody(BaseModel):
    giveaway_id: int


class CaseBody(BaseModel):
    case_id: int


@app.get("/")
async def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/health")
async def health():
    return {"status": "ok", "app": "OG'ALAR STARS"}


@app.get("/api/me")
async def me(authorization: str | None = Header(default=None)):
    user_id, user = auth(authorization)
    with db() as con:
        coins = con.execute("SELECT coins FROM balances WHERE user_id=?", (user_id,)).fetchone()["coins"]
        phone = con.execute("SELECT phone FROM users WHERE user_id=?", (user_id,)).fetchone()["phone"]
    digits = "".join(ch for ch in phone if ch.isdigit())
    return {"user_id": user_id, "first_name": user.get("first_name", ""),
            "last_name": user.get("last_name", ""), "coins": coins, "card_last4": digits[-4:]}


@app.get("/api/giveaways")
async def giveaways(authorization: str | None = Header(default=None)):
    user_id, _ = auth(authorization)
    with db() as con:
        rows = con.execute("""
            SELECT g.id,g.title,g.description,g.prize,g.ends_at,
                   COUNT(e.id) AS participants,
                   EXISTS(SELECT 1 FROM giveaway_entries mine WHERE mine.giveaway_id=g.id AND mine.user_id=?) AS joined
            FROM giveaways g LEFT JOIN giveaway_entries e ON e.giveaway_id=g.id
            WHERE g.active=1 GROUP BY g.id ORDER BY g.id DESC
        """, (user_id,)).fetchall()
    return [dict(row) for row in rows]


@app.post("/api/giveaways/join")
async def join_giveaway(body: JoinBody, authorization: str | None = Header(default=None)):
    user_id, _ = auth(authorization)
    with db() as con:
        item = con.execute("SELECT id FROM giveaways WHERE id=? AND active=1", (body.giveaway_id,)).fetchone()
        if not item:
            raise HTTPException(404, "Giveaway topilmadi yoki tugagan.")
        try:
            con.execute("INSERT INTO giveaway_entries(giveaway_id,user_id) VALUES(?,?)", (body.giveaway_id,user_id))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Sen bu giveaway'da allaqachon qatnashyapsan.")
        count = con.execute("SELECT COUNT(*) FROM giveaway_entries WHERE giveaway_id=?", (body.giveaway_id,)).fetchone()[0]
    return {"ok": True, "participants": count}


@app.get("/api/cases")
async def cases(authorization: str | None = Header(default=None)):
    auth(authorization)
    with db() as con:
        return [dict(row) for row in con.execute("SELECT id,title,cost,reward_min,reward_max FROM cases WHERE active=1 ORDER BY cost").fetchall()]


@app.post("/api/cases/open")
async def open_case(body: CaseBody, authorization: str | None = Header(default=None)):
    user_id, _ = auth(authorization)
    with db() as con:
        item = con.execute("SELECT * FROM cases WHERE id=? AND active=1", (body.case_id,)).fetchone()
        if not item:
            raise HTTPException(404, "Case topilmadi.")
        balance = con.execute("SELECT coins FROM balances WHERE user_id=?", (user_id,)).fetchone()["coins"]
        if balance < item["cost"]:
            raise HTTPException(400, f"Coin yetarli emas. Kerak: {item['cost']}, senda: {balance}.")
        prize = random.randint(item["reward_min"], item["reward_max"])
        con.execute("UPDATE balances SET coins=coins-?+? WHERE user_id=?", (item["cost"], prize, user_id))
        con.execute("INSERT INTO rewards(user_id,title,details,status) VALUES(?,?,?,?)",
                    (user_id, f"{item['title']} natijasi", f"{prize} OGALAR COINS", "received"))
        new_balance = con.execute("SELECT coins FROM balances WHERE user_id=?", (user_id,)).fetchone()["coins"]
    return {"ok": True, "prize": prize, "balance": new_balance}


@app.post("/api/games/daily")
async def daily_game(authorization: str | None = Header(default=None)):
    user_id, _ = auth(authorization)
    today = time.strftime("%Y-%m-%d", time.gmtime())
    with db() as con:
        try:
            con.execute("INSERT INTO game_claims(user_id,claim_date,reward) VALUES(?,?,?)", (user_id,today,50))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Bugungi kunlik bonusni olib bo'lgansan. Ertaga qayt.")
        con.execute("UPDATE balances SET coins=coins+50 WHERE user_id=?", (user_id,))
        con.execute("INSERT INTO rewards(user_id,title,details,status) VALUES(?,?,?,?)",
                    (user_id,"Kunlik mini-o'yin bonusi","+50 OGALAR COINS","received"))
        balance = con.execute("SELECT coins FROM balances WHERE user_id=?", (user_id,)).fetchone()["coins"]
    return {"ok": True, "reward": 50, "balance": balance}


@app.get("/api/player/progress")
async def player_progress(authorization: str | None = Header(default=None)):
    user_id, _ = auth(authorization)
    now = time.time()
    with db() as con:
        con.execute("INSERT OR IGNORE INTO player_progress(user_id,energy,energy_updated) VALUES(?,100,?)",(user_id,now))
        row=con.execute("SELECT xp,energy,energy_updated FROM player_progress WHERE user_id=?",(user_id,)).fetchone()
        restored=min(100,int((now-row["energy_updated"])/300))
        energy=min(100,row["energy"]+restored)
        updated=row["energy_updated"]+(restored*300)
        con.execute("UPDATE player_progress SET energy=?,energy_updated=? WHERE user_id=?",(energy,updated,user_id))
    level=(row["xp"]//100)+1
    xp=row["xp"]%100
    return {"level":level,"xp":xp,"next_level_xp":100,"xp_percent":xp,"energy":energy,"max_energy":100}

@app.post("/api/games/finish")
async def finish_game(payload: dict, authorization: str | None = Header(default=None)):
    user_id, _ = auth(authorization)
    game=str(payload.get("game",""))
    if game not in {"memory","merge"}:
        raise HTTPException(400,"Oyin turi notogri.")
    now=time.time()
    with db() as con:
        con.execute("INSERT OR IGNORE INTO player_progress(user_id,energy,energy_updated) VALUES(?,100,?)",(user_id,now))
        row=con.execute("SELECT xp,energy,energy_updated FROM player_progress WHERE user_id=?",(user_id,)).fetchone()
        restored=min(100,int((now-row["energy_updated"])/300))
        energy=min(100,row["energy"]+restored)
        if energy<10:
            raise HTTPException(400,"Energy yetarli emas. 5 daqiqada 1 energy tiklanadi.")
        xp_gain=25 if game=="memory" else 15
        new_energy=energy-10
        con.execute("UPDATE player_progress SET xp=xp+?,energy=?,energy_updated=? WHERE user_id=?",(xp_gain,new_energy,now,user_id))
        con.execute("UPDATE balances SET coins=coins+5 WHERE user_id=?",(user_id,))
        con.execute("INSERT INTO rewards(user_id,title,details,status) VALUES(?,?,?,?)",(user_id,"Mini game mukofoti",f"+{xp_gain} XP, +5 coins","received"))
        coins=con.execute("SELECT coins FROM balances WHERE user_id=?",(user_id,)).fetchone()["coins"]
    return {"ok":True,"xp_gained":xp_gain,"energy":new_energy,"coins":coins}


@app.get("/api/rewards")
async def rewards(authorization: str | None = Header(default=None)):
    user_id, _ = auth(authorization)
    with db() as con:
        rows = con.execute("SELECT id,title,details,status,created_at FROM rewards WHERE user_id=? ORDER BY id DESC LIMIT 50", (user_id,)).fetchall()
        gifts = con.execute("SELECT id,gift_name,status,created_at FROM gift_requests WHERE user_id=? ORDER BY id DESC LIMIT 50", (user_id,)).fetchall()
    return {"activity":[dict(row) for row in rows], "prize_requests":[dict(row) for row in gifts]}


@app.post("/api/admin/giveaways")
async def create_giveaway(payload: dict, authorization: str | None = Header(default=None)):
    user_id, _ = auth(authorization)
    if user_id not in ADMIN_IDS:
        raise HTTPException(403, "Faqat admin.")
    title = str(payload.get("title","")).strip()[:100]
    prize = str(payload.get("prize","")).strip()[:100]
    description = str(payload.get("description","")).strip()[:500]
    if not title or not prize:
        raise HTTPException(400, "Sarlavha va sovrin kerak.")
    with db() as con:
        cur=con.execute("INSERT INTO giveaways(title,description,prize,ends_at) VALUES(?,?,?,?)",
                        (title,description,prize,payload.get("ends_at")))
    return {"ok":True,"id":cur.lastrowid}


@app.post("/api/admin/cases")
async def create_case(payload: dict, authorization: str | None = Header(default=None)):
    user_id, _ = auth(authorization)
    if user_id not in ADMIN_IDS:
        raise HTTPException(403, "Faqat admin.")
    try:
        title=str(payload["title"]).strip()[:80]
        cost=int(payload["cost"]); low=int(payload["reward_min"]); high=int(payload["reward_max"])
    except Exception:
        raise HTTPException(400, "Case ma'lumotlari noto'g'ri.")
    if not title or cost<1 or low<0 or high<low or high>100000:
        raise HTTPException(400, "Case qiymatlarini tekshir.")
    with db() as con:
        cur=con.execute("INSERT INTO cases(title,cost,reward_min,reward_max) VALUES(?,?,?,?)",(title,cost,low,high))
    return {"ok":True,"id":cur.lastrowid}


init_db()
