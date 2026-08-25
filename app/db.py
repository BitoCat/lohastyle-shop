import os
import json
import psycopg
from psycopg.rows import dict_row

_conn = None


def _connect():
    global _conn
    url = os.environ.get("DATABASE_URL", "")
    if not url:
        raise RuntimeError("DATABASE_URL 未設定")
    _conn = psycopg.connect(url, row_factory=dict_row, autocommit=True)
    return _conn


def query(sql, params=None, one=False):
    global _conn
    if _conn is None or _conn.closed:
        _connect()
    try:
        cur = _conn.execute(sql, params or ())
    except psycopg.OperationalError:
        _connect()
        cur = _conn.execute(sql, params or ())
    if cur.description is None:
        return None
    rows = cur.fetchall()
    if one:
        return rows[0] if rows else None
    return rows


def init_db():
    """建立商城訂單表(與寺廟資料表分開,前綴 shop_)。"""
    query("""
    create table if not exists shop_orders (
        id                uuid primary key default gen_random_uuid(),
        merchant_trade_no text unique not null,
        product_name      text not null,
        unit_price        integer not null,
        qty               integer not null,
        amount            integer not null,
        buyer_name        text,
        buyer_phone       text,
        buyer_email       text,
        buyer_addr        text,
        note              text,
        status            text not null default 'pending',
        payment_type      text,
        ecpay_trade_no    text,
        payment_info      jsonb,
        created_at        timestamptz not null default now(),
        paid_at           timestamptz
    );
    """)
