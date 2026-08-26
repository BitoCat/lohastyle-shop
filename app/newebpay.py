"""藍新金流 NewebPay 幕前支付(MPG)串接工具。

加密:AES-256-CBC(key=HashKey 32碼, iv=HashIV 16碼, PKCS7 padding)→ 轉 hex
雜湊:SHA256( "HashKey=xxx&" + TradeInfo + "&HashIV=xxx" ) 轉大寫
"""
import hashlib
import json
from urllib.parse import urlencode, parse_qsl
from Crypto.Cipher import AES


def _pad(s):
    block = 16
    pad = block - (len(s) % block)
    return s + (chr(pad) * pad)


def _unpad(s):
    if not s:
        return s
    pad = s[-1]
    if 0 < pad <= 16:
        return s[:-pad]
    return s


def encrypt(params, hash_key, hash_iv):
    """把參數 dict 加密成 hex 字串(TradeInfo)。"""
    raw = urlencode(params)
    data = _pad(raw).encode("utf-8")
    cipher = AES.new(hash_key.encode("utf-8"), AES.MODE_CBC, hash_iv.encode("utf-8"))
    enc = cipher.encrypt(data)
    return enc.hex()


def decrypt(hex_str, hash_key, hash_iv):
    """把藍新回傳的 hex 字串解密,回傳明文(通常是 JSON 字串)。"""
    cipher = AES.new(hash_key.encode("utf-8"), AES.MODE_CBC, hash_iv.encode("utf-8"))
    dec = cipher.decrypt(bytes.fromhex(hex_str))
    text = dec.decode("utf-8", errors="ignore")
    text = _unpad_text(text)
    return text


def _unpad_text(text):
    # 去除 PKCS7 尾端字元與不可見字元
    if text and ord(text[-1]) <= 16:
        text = text[:-ord(text[-1])]
    return text.strip("\x00").strip()


def trade_sha(trade_info_hex, hash_key, hash_iv):
    raw = "HashKey=%s&%s&HashIV=%s" % (hash_key, trade_info_hex, hash_iv)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest().upper()


def parse_result(plain):
    """解析解密後的明文為 dict。RespondType=JSON 時為 JSON;否則為 query string。"""
    plain = plain.strip()
    try:
        return json.loads(plain)
    except Exception:
        return dict(parse_qsl(plain))


def build_trade_params(cfg, order_no, amount, item_desc, email, base_url):
    """組出 MPG 交易參數(尚未加密)。不指定付款方式旗標 = 顯示商店已啟用的全部方式。"""
    import time
    p = {
        "MerchantID": cfg["NEWEBPAY_MERCHANT_ID"],
        "RespondType": "JSON",
        "TimeStamp": str(int(time.time())),
        "Version": "2.0",
        "MerchantOrderNo": order_no,
        "Amt": int(amount),
        "ItemDesc": item_desc,
        "Email": email or "",
        "LoginType": 0,
        "NotifyURL": base_url + "/pay/notify",     # 伺服器端付款通知
        "ReturnURL": base_url + "/pay/return",     # 付款後瀏覽器導回
        "ClientBackURL": base_url + "/",           # 返回商店
    }
    return p


def create_payment(cfg, order_no, amount, item_desc, email, base_url):
    """回傳送往藍新閘道所需的表單欄位。"""
    params = build_trade_params(cfg, order_no, amount, item_desc, email, base_url)
    hk = cfg["NEWEBPAY_HASH_KEY"]
    hiv = cfg["NEWEBPAY_HASH_IV"]
    trade_info = encrypt(params, hk, hiv)
    return {
        "MerchantID": cfg["NEWEBPAY_MERCHANT_ID"],
        "TradeInfo": trade_info,
        "TradeSha": trade_sha(trade_info, hk, hiv),
        "Version": "2.0",
    }
