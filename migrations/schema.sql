-- =====================================================================
-- 吉品樂活商城 訂單表(與寺廟系統資料表分開,前綴 shop_)
-- 在 Supabase → SQL Editor 貼上執行
-- =====================================================================
create table if not exists shop_orders (
    id                uuid primary key default gen_random_uuid(),
    merchant_trade_no text unique not null,        -- 綠界訂單編號
    product_name      text not null,
    unit_price        integer not null,
    qty               integer not null,
    amount            integer not null,             -- 總金額
    buyer_name        text,
    buyer_phone       text,
    buyer_email       text,
    buyer_addr        text,
    note              text,
    status            text not null default 'pending',  -- pending/awaiting_payment/paid/failed
    payment_type      text,                          -- Credit/ATM/CVS/BARCODE
    ecpay_trade_no    text,                          -- 綠界交易編號
    payment_info      jsonb,                         -- ATM/超商 繳費資訊
    created_at        timestamptz not null default now(),
    paid_at           timestamptz
);
