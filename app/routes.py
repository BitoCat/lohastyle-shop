import json
import random
from datetime import datetime, timezone, timedelta
from flask import (
    Blueprint, render_template, request, redirect, url_for, session,
    current_app, Response, abort
)
from .db import query
from . import ecpay

bp = Blueprint("shop", __name__)
TW = timezone(timedelta(hours=8))

PAYMENT_LABELS = {
    "Credit": "信用卡", "ATM": "ATM 轉帳", "WebATM": "網路 ATM",
    "CVS": "超商代碼", "BARCODE": "超商條碼",
}


def _now_tw():
    return datetime.now(TW)


def _gen_trade_no():
    # 綠界 MerchantTradeNo 需唯一、僅英數,長度 <= 20
    return "GP" + _now_tw().strftime("%y%m%d%H%M%S") + str(random.randint(10, 99))


# ---------------- 商品頁 ----------------
@bp.route("/")
def index():
    return render_template("index.html",
                           price=current_app.config["PRODUCT_PRICE"])


# ---------------- 建立訂單 → 導向綠界 ----------------
@bp.route("/pay/create", methods=["POST"])
def pay_create():
    cfg = current_app.config
    try:
        qty = max(1, int(request.form.get("qty", "1")))
    except ValueError:
        qty = 1
    name = (request.form.get("name") or "").strip()
    phone = (request.form.get("phone") or "").strip()
    email = (request.form.get("email") or "").strip()
    addr = (request.form.get("addr") or "").strip()
    note = (request.form.get("note") or "").strip()

    if not name or not phone:
        return "缺少收件人姓名或電話", 400

    price = int(cfg["PRODUCT_PRICE"])
    amount = price * qty
    product_name = cfg["PRODUCT_NAME"]
    trade_no = _gen_trade_no()

    # 寫入訂單(pending)
    if cfg.get("DATABASE_URL"):
        query("""insert into shop_orders
                 (merchant_trade_no, product_name, unit_price, qty, amount,
                  buyer_name, buyer_phone, buyer_email, buyer_addr, note, status)
                 values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'pending')""",
              (trade_no, product_name, price, qty, amount,
               name, phone, email, addr, note))

    trade_date = _now_tw().strftime("%Y/%m/%d %H:%M:%S")
    item_name = "%s x%d" % (product_name, qty)
    params = ecpay.build_order_params(
        cfg, trade_no, trade_date, amount, item_name,
        "吉品樂活國際-線上訂購", cfg["BASE_URL"])

    if cfg.get("ECPAY_ENV") == "production":
        endpoint = "https://payment.ecpay.com.tw/Cashier/AioCheckOut/V5"
    else:
        endpoint = "https://payment-stage.ecpay.com.tw/Cashier/AioCheckOut/V5"

    return render_template("pay_redirect.html", endpoint=endpoint, params=params)


# ---------------- 綠界:伺服器端付款結果通知 ----------------
@bp.route("/pay/return", methods=["POST"])
def pay_return():
    cfg = current_app.config
    form = request.form.to_dict()
    if not ecpay.verify_callback(form, cfg["ECPAY_HASH_KEY"], cfg["ECPAY_HASH_IV"]):
        current_app.logger.warning("ECPay return 驗證失敗: %s", form.get("MerchantTradeNo"))
        return "0|CheckMacValue Error"

    trade_no = form.get("MerchantTradeNo")
    rtn_code = form.get("RtnCode")
    pay_type = (form.get("PaymentType") or "").split("_")[0]
    ecpay_tno = form.get("TradeNo")

    if cfg.get("DATABASE_URL"):
        if rtn_code == "1":
            query("""update shop_orders set status='paid', payment_type=%s,
                     ecpay_trade_no=%s, paid_at=now() where merchant_trade_no=%s""",
                  (pay_type, ecpay_tno, trade_no))
        else:
            query("""update shop_orders set status='failed', payment_type=%s,
                     ecpay_trade_no=%s where merchant_trade_no=%s""",
                  (pay_type, ecpay_tno, trade_no))
    return "1|OK"


# ---------------- 綠界:ATM/超商 取號通知(伺服器) ----------------
@bp.route("/pay/info", methods=["POST"])
def pay_info():
    cfg = current_app.config
    form = request.form.to_dict()
    if not ecpay.verify_callback(form, cfg["ECPAY_HASH_KEY"], cfg["ECPAY_HASH_IV"]):
        return "0|CheckMacValue Error"
    trade_no = form.get("MerchantTradeNo")
    info = {k: form.get(k) for k in (
        "PaymentType", "BankCode", "vAccount", "ExpireDate",
        "PaymentNo", "Barcode1", "Barcode2", "Barcode3") if form.get(k)}
    if cfg.get("DATABASE_URL"):
        query("""update shop_orders set status='awaiting_payment',
                 payment_type=%s, payment_info=%s where merchant_trade_no=%s""",
              ((form.get("PaymentType") or "").split("_")[0],
               json.dumps(info, ensure_ascii=False), trade_no))
    return "1|OK"


# ---------------- 綠界:信用卡付款後,瀏覽器導回 ----------------
@bp.route("/pay/result", methods=["POST", "GET"])
def pay_result():
    form = request.form.to_dict() if request.method == "POST" else request.args.to_dict()
    trade_no = form.get("MerchantTradeNo")
    rtn_code = form.get("RtnCode")
    ok = (rtn_code == "1")
    order = None
    if current_app.config.get("DATABASE_URL") and trade_no:
        order = query("select * from shop_orders where merchant_trade_no=%s",
                      (trade_no,), one=True)
    return render_template("pay_result.html", ok=ok, order=order,
                           trade_no=trade_no, info=None)


# ---------------- 綠界:ATM/超商 取號後,瀏覽器導回(顯示繳費資訊) ----------------
@bp.route("/pay/redirect", methods=["POST", "GET"])
def pay_redirect_back():
    form = request.form.to_dict() if request.method == "POST" else request.args.to_dict()
    trade_no = form.get("MerchantTradeNo")
    order = None
    if current_app.config.get("DATABASE_URL") and trade_no:
        order = query("select * from shop_orders where merchant_trade_no=%s",
                      (trade_no,), one=True)
    info = {}
    if order and order.get("payment_info"):
        info = order["payment_info"] if isinstance(order["payment_info"], dict) \
            else json.loads(order["payment_info"])
    # 若尚未收到 info 通知,退而用回傳表單內容
    if not info:
        info = {k: form.get(k) for k in (
            "PaymentType", "BankCode", "vAccount", "ExpireDate",
            "PaymentNo", "Barcode1", "Barcode2", "Barcode3") if form.get(k)}
    return render_template("pay_result.html", ok=True, order=order,
                           trade_no=trade_no, info=info, awaiting=True)


@bp.route("/pay/done", methods=["GET", "POST"])
def pay_done():
    return render_template("pay_result.html", ok=None, order=None, trade_no=None, info=None)


# ---------------- 訂單後台 ----------------
@bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("pw") == current_app.config["ADMIN_PASSWORD"]:
            session["shop_admin"] = True
            return redirect(url_for("shop.admin"))
        return render_template("admin_login.html", error=True)
    return render_template("admin_login.html", error=False)


@bp.route("/admin/logout")
def admin_logout():
    session.pop("shop_admin", None)
    return redirect(url_for("shop.admin_login"))


@bp.route("/admin")
def admin():
    if not session.get("shop_admin"):
        return redirect(url_for("shop.admin_login"))
    orders = []
    stats = {"paid": 0, "pending": 0, "awaiting": 0, "revenue": 0}
    if current_app.config.get("DATABASE_URL"):
        orders = query("select * from shop_orders order by created_at desc") or []
        for o in orders:
            if o["status"] == "paid":
                stats["paid"] += 1
                stats["revenue"] += o["amount"]
            elif o["status"] == "awaiting_payment":
                stats["awaiting"] += 1
            elif o["status"] == "pending":
                stats["pending"] += 1
    return render_template("admin.html", orders=orders, stats=stats,
                           labels=PAYMENT_LABELS)


@bp.route("/healthz")
def healthz():
    return {"ok": True}, 200
