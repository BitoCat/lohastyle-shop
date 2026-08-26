import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-shop-secret-change-me")
    DATABASE_URL = os.environ.get("DATABASE_URL", "")

    # 商品
    PRODUCT_NAME = "吉億蕃茄紅素膠囊"
    PRODUCT_PRICE = int(os.environ.get("PRODUCT_PRICE", "1680"))

    # 藍新金流 NewebPay(MPG 幕前支付)
    # 測試/正式切換
    NEWEBPAY_ENV = os.environ.get("NEWEBPAY_ENV", "test")  # test / production
    NEWEBPAY_MERCHANT_ID = os.environ.get("NEWEBPAY_MERCHANT_ID", "")
    NEWEBPAY_HASH_KEY = os.environ.get("NEWEBPAY_HASH_KEY", "")
    NEWEBPAY_HASH_IV = os.environ.get("NEWEBPAY_HASH_IV", "")

    # 本站對外網址(給藍新回傳/導回用)
    BASE_URL = os.environ.get("BASE_URL", "http://localhost:8080")

    # 訂單後台密碼
    ADMIN_PASSWORD = os.environ.get("SHOP_ADMIN_PASSWORD", "admin1234")


def newebpay_gateway():
    if os.environ.get("NEWEBPAY_ENV", "test") == "production":
        return "https://core.newebpay.com/MPG/mpg_gateway"
    return "https://ccore.newebpay.com/MPG/mpg_gateway"
