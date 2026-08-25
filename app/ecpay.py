"""綠界 ECPay 全方位金流(AIO)串接工具。

CheckMacValue 演算法依綠界官方 SDK:
  1. 參數依「參數名稱」不分大小寫 A→Z 排序
  2. 前後加上 HashKey / HashIV,組成字串
  3. 整串做 URL encode(.NET 風格)後轉小寫
  4. 還原部分符號
  5. SHA256,轉大寫
"""
import hashlib
from urllib.parse import quote_plus


def _dotnet_urlencode_lower(s):
    enc = quote_plus(s).lower()
    # 綠界 .NET UrlEncode 還原對照
    reps = {
        "%2d": "-", "%5f": "_", "%2e": ".", "%21": "!",
        "%2a": "*", "%28": "(", "%29": ")",
    }
    for k, v in reps.items():
        enc = enc.replace(k, v)
    return enc


def check_mac_value(params, hash_key, hash_iv):
    items = sorted(params.items(), key=lambda kv: kv[0].lower())
    raw = "HashKey=" + hash_key
    for k, v in items:
        raw += "&" + k + "=" + str(v)
    raw += "&HashIV=" + hash_iv
    enc = _dotnet_urlencode_lower(raw)
    return hashlib.sha256(enc.encode("utf-8")).hexdigest().upper()


def build_order_params(cfg, merchant_trade_no, trade_date, amount,
                       item_name, trade_desc, base_url):
    """組出綠界結帳所需參數(含 CheckMacValue)。"""
    params = {
        "MerchantID": cfg["ECPAY_MERCHANT_ID"],
        "MerchantTradeNo": merchant_trade_no,
        "MerchantTradeDate": trade_date,          # yyyy/MM/dd HH:mm:ss
        "PaymentType": "aio",
        "TotalAmount": str(amount),
        "TradeDesc": trade_desc,
        "ItemName": item_name,
        "ReturnURL": base_url + "/pay/return",            # 伺服器端付款結果通知
        "OrderResultURL": base_url + "/pay/result",       # 信用卡付款後瀏覽器導回
        "ClientBackURL": base_url + "/pay/done",          # 返回商店按鈕
        "PaymentInfoURL": base_url + "/pay/info",         # ATM/超商 取號通知(伺服器)
        "ClientRedirectURL": base_url + "/pay/redirect",  # ATM/超商 取號後導回
        "ChoosePayment": "ALL",                            # 全部付款方式
        "EncryptType": "1",                                # SHA256
    }
    params["CheckMacValue"] = check_mac_value(
        params, cfg["ECPAY_HASH_KEY"], cfg["ECPAY_HASH_IV"])
    return params


def verify_callback(form, hash_key, hash_iv):
    """驗證綠界回傳資料的 CheckMacValue 是否正確。"""
    data = {k: v for k, v in form.items() if k != "CheckMacValue"}
    expected = check_mac_value(data, hash_key, hash_iv)
    got = (form.get("CheckMacValue") or "").upper()
    return expected == got
