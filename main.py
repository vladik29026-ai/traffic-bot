import os
import json
import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
CHAT_ID = os.environ.get("CHAT_ID", "")
SECRET = os.environ.get("POSTBACK_SECRET", "mysecret")

DB = "conversions.db"

# ─── База данных ────────────────────────────────────────────────────────────

def init_db():
    conn = sqlite3.connect(DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS conversions (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            ts        TEXT    DEFAULT (datetime('now')),
            campaign  TEXT,
            offer     TEXT,
            payout    REAL    DEFAULT 0,
            currency  TEXT    DEFAULT 'USD',
            status    TEXT    DEFAULT 'approved',
            click_id  TEXT,
            geo       TEXT,
            source    TEXT,
            extra     TEXT
        )
    """)
    conn.commit()
    conn.close()

def save_conversion(data: dict) -> int:
    conn = sqlite3.connect(DB)
    cur = conn.execute("""
        INSERT INTO conversions (campaign, offer, payout, currency, status, click_id, geo, source, extra)
        VALUES (?,?,?,?,?,?,?,?,?)
    """, (
        data.get("campaign", ""),
        data.get("offer", ""),
        float(data.get("payout", 0) or 0),
        data.get("currency", "USD"),
        data.get("status", "approved"),
        data.get("click_id", ""),
        data.get("geo", ""),
        data.get("source", ""),
        json.dumps({k: v for k, v in data.items()
                    if k not in ("campaign","offer","payout","currency","status","click_id","geo","source","secret")}),
    ))
    conn.commit()
    row_id = cur.lastrowid
    conn.close()
    return row_id

def get_stats():
    conn = sqlite3.connect(DB)
    rows = conn.execute("""
        SELECT
            COUNT(*)                                    as total,
            COALESCE(SUM(payout),0)                    as revenue,
            COUNT(CASE WHEN status='approved' THEN 1 END) as approved,
            COUNT(CASE WHEN status='pending'  THEN 1 END) as pending,
            COUNT(CASE WHEN status='rejected' THEN 1 END) as rejected
        FROM conversions
    """).fetchone()
    conn.close()
    return dict(zip(("total","revenue","approved","pending","rejected"), rows))

def get_recent(limit=5):
    conn = sqlite3.connect(DB)
    rows = conn.execute("""
        SELECT ts, campaign, offer, payout, currency, status, geo
        FROM conversions ORDER BY id DESC LIMIT ?
    """, (limit,)).fetchall()
    conn.close()
    return rows

# ─── Telegram ────────────────────────────────────────────────────────────────

def tg(text: str):
    if not BOT_TOKEN or not CHAT_ID:
        print("TG not configured:", text)
        return
    requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        json={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"},
        timeout=10,
    )

def fmt_conversion(data: dict, row_id: int) -> str:
    status_emoji = {"approved": "✅", "pending": "⏳", "rejected": "❌"}.get(
        str(data.get("status", "")).lower(), "🔔"
    )
    payout = float(data.get("payout", 0) or 0)
    lines = [
        f"{status_emoji} <b>Новая конверсия #{row_id}</b>",
        f"",
        f"💰 <b>Выплата:</b> {payout:.2f} {data.get('currency','USD')}",
        f"📢 <b>Кампания:</b> {data.get('campaign') or '—'}",
        f"🎯 <b>Оффер:</b> {data.get('offer') or '—'}",
        f"🌍 <b>ГЕО:</b> {data.get('geo') or '—'}",
        f"📡 <b>Источник:</b> {data.get('source') or '—'}",
        f"🆔 <b>Click ID:</b> <code>{data.get('click_id') or '—'}</code>",
        f"🕐 <b>Время:</b> {datetime.utcnow().strftime('%d.%m.%Y %H:%M')} UTC",
    ]
    return "\n".join(lines)

# ─── Маршруты ────────────────────────────────────────────────────────────────

@app.route("/postback", methods=["GET", "POST"])
def postback():
    """
    Универсальный постбэк-эндпоинт.
    Принимает GET и POST (JSON или form-data).

    Параметры (все необязательные):
      secret, campaign, offer, payout, currency,
      status, click_id, geo, source  + любые доп. поля
    """
    if request.method == "POST":
        data = request.get_json(silent=True) or request.form.to_dict()
    else:
        data = request.args.to_dict()

    # Проверка секрета (если задан)
    if SECRET and data.get("secret") != SECRET:
        return jsonify({"ok": False, "error": "invalid secret"}), 403

    row_id = save_conversion(data)
    msg = fmt_conversion(data, row_id)
    tg(msg)

    return jsonify({"ok": True, "id": row_id})


@app.route("/stats", methods=["GET"])
def stats():
    """Быстрая сводка — можно открыть в браузере."""
    s = get_stats()
    recent = get_recent(5)
    lines = [
        "📊 <b>Сводка конверсий</b>",
        "",
        f"Всего:      {s['total']}",
        f"Approved:   {s['approved']}",
        f"Pending:    {s['pending']}",
        f"Rejected:   {s['rejected']}",
        f"Выплачено:  ${s['revenue']:.2f}",
        "",
        "— Последние 5 —",
    ]
    for r in recent:
        ts, camp, offer, payout, cur, status, geo = r
        lines.append(f"{ts[:16]}  {status:8}  ${payout:.2f}{cur}  {camp or offer or '—'}  {geo or ''}")
    return "<pre>" + "\n".join(lines) + "</pre>"


@app.route("/tg_stats", methods=["GET"])
def tg_stats():
    """Отправить сводку в Telegram."""
    s = get_stats()
    msg = (
        f"📊 <b>Статистика конверсий</b>\n\n"
        f"✅ Approved:  <b>{s['approved']}</b>\n"
        f"⏳ Pending:   <b>{s['pending']}</b>\n"
        f"❌ Rejected:  <b>{s['rejected']}</b>\n"
        f"─────────────────\n"
        f"📦 Всего:     <b>{s['total']}</b>\n"
        f"💰 Выплачено: <b>${s['revenue']:.2f}</b>"
    )
    tg(msg)
    return jsonify({"ok": True})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"ok": True, "ts": datetime.utcnow().isoformat()})


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
