import json
import random
from datetime import datetime, timezone, timedelta
from flask import (
    Blueprint, render_template, request, redirect, url_for, session,
    current_app
)
from .db import query
from . import newebpay
from .config import newebpay_gateway

bp = Blueprint("shop", __name__)
TW = timezone(timedelta(hours=8))

PAYMENT_LABELS = {
    "CREDIT": "信用卡", "CreditCard": "信用卡",
    "WEBATM": "網路 ATM", "VACC": "ATM 轉帳", "ATM": "ATM 轉帳",
    "CVS": "超商代碼", "BARCODE": "超商條碼",
    "LINEPAY": "LINE Pay", "APPLEPAY": "Apple Pay", "GOOGLEPAY": "Google Pay",
    "ANDROIDPAY": "Google Pay", "SAMSUNGPAY": "Samsung Pay",
}


def _now_tw():
    return datetime.now(TW)


def _gen_order_no():
    return "GP" + _now_tw().strftime("%y%m%d%H%M%S") + str(random.randint(10, 99))


@bp.route("/")
def index():
    return render_template("index.html", price=current_app.config["PRODUCT_PRICE"])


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
    order_no = _gen_order_no()

    if cfg.get("DATABASE_URL"):
        query("""insert into shop_orders
                 (merchant_trade_no, product_name, unit_price, qty, amount,
                  buyer_name, buyer_phone, buyer_email, buyer_addr, note, status)
                 values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'pending')""",
              (order_no, product_name, price, qty, amount,
               name, phone, email, addr, note))

    item_desc = "%s x%d" % (product_name, qty)
    form_fields = newebpay.create_payment(
        cfg, order_no, amount, item_desc, email, cfg["BASE_URL"])
    gateway = newebpay_gateway()
    return render_template("pay_redirect.html", endpoint=gateway, params=form_fields)


def _handle_result(cfg, form):
    trade_info = form.get("TradeInfo")
    trade_sha = form.get("TradeSha")
    if not trade_info:
        return None, "error", {}
    expect = newebpay.trade_sha(trade_info, cfg["NEWEBPAY_HASH_KEY"], cfg["NEWEBPAY_HASH_IV"])
    if trade_sha and expect != trade_sha.upper():
        current_app.logger.warning("NewebPay TradeSha 驗證失敗")
        return None, "error", {}
    plain = newebpay.decrypt(trade_info, cfg["NEWEBPAY_HASH_KEY"], cfg["NEWEBPAY_HASH_IV"])
    data = newebpay.parse_result(plain)
    status = data.get("Status")
    result = data.get("Result") or {}
    if isinstance(result, str):
        try:
            result = json.loads(result)
        except Exception:
            result = {}
    order_no = result.get("MerchantOrderNo")
    return order_no, status, result


@bp.route("/pay/notify", methods=["POST"])
def pay_notify():
    cfg = current_app.config
    order_no, status, result = _handle_result(cfg, request.form.to_dict())
    if not order_no:
        return "0", 400
    pay_type = result.get("PaymentType")
    trade_no = result.get("TradeNo")
    if cfg.get("DATABASE_URL"):
        if status == "SUCCESS":
            if result.get("PayTime") or pay_type in ("CREDIT", "CreditCard",
                                                     "LINEPAY", "APPLEPAY",
                                                     "ANDROIDPAY", "SAMSUNGPAY", "WEBATM"):
                query("""update shop_orders set status='paid', payment_type=%s,
                         ecpay_trade_no=%s, paid_at=now() where merchant_trade_no=%s""",
                      (pay_type, trade_no, order_no))
            else:
                info = {k: result.get(k) for k in (
                    "PaymentType", "BankCode", "CodeNo", "Barcode1", "Barcode2",
                    "Barcode3", "ExpireDate") if result.get(k)}
                query("""update shop_orders set status='awaiting_payment', payment_type=%s,
                         ecpay_trade_no=%s, payment_info=%s where merchant_trade_no=%s""",
                      (pay_type, trade_no, json.dumps(info, ensure_ascii=False), order_no))
        else:
            query("""update shop_orders set status='failed', payment_type=%s
                     where merchant_trade_no=%s""", (pay_type, order_no))
    return "1|OK"


@bp.route("/pay/return", methods=["POST", "GET"])
def pay_return():
    cfg = current_app.config
    form = request.form.to_dict() if request.method == "POST" else request.args.to_dict()
    order_no, status, result = _handle_result(cfg, form)
    order = None
    if cfg.get("DATABASE_URL") and order_no:
        order = query("select * from shop_orders where merchant_trade_no=%s",
                      (order_no,), one=True)
    pay_type = result.get("PaymentType", "")
    is_code = pay_type in ("VACC", "CVS", "BARCODE") and not result.get("PayTime")
    info = {}
    if is_code:
        info = {k: result.get(k) for k in (
            "BankCode", "CodeNo", "Barcode1", "Barcode2", "Barcode3",
            "ExpireDate") if result.get(k)}
    ok = (status == "SUCCESS") and not is_code
    return render_template("pay_result.html", ok=ok, order=order,
                           trade_no=order_no, info=info if is_code else None,
                           awaiting=is_code)


@bp.route("/pay/done", methods=["GET", "POST"])
def pay_done():
    return render_template("pay_result.html", ok=None, order=None, trade_no=None, info=None)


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
    return render_template("admin.html", orders=orders, stats=stats, labels=PAYMENT_LABELS)


@bp.route("/healthz")
def healthz():
    return {"ok": True}, 200
