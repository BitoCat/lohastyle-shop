import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-shop-secret-change-me")
    DATABASE_URL = os.environ.get("DATABASE_URL", "")

    # 商品(單一商品,日後可擴充)
    PRODUCT_NAME = "吉億蕃茄紅素膠囊"
    PRODUCT_PRICE = int(os.environ.get("PRODUCT_PRICE", "1680"))

    # 綠界 ECPay
    # 測試環境預設帶綠界官方測試金鑰;正式上線時在 Railway 覆蓋這三個變數並把 ECPAY_ENV 設為 production
    ECPAY_ENV = os.environ.get("ECPAY_ENV", "stage")  # stage / production
    ECPAY_MERCHANT_ID = os.environ.get("ECPAY_MERCHANT_ID", "2000132")
    ECPAY_HASH_KEY = os.environ.get("ECPAY_HASH_KEY", "5294y06JbISpM5x9")
    ECPAY_HASH_IV = os.environ.get("ECPAY_HASH_IV", "v77hoKGq4kWxNNIS")

    # 本站對外網址(給綠界回傳/導回用),Railway 上要設成實際網址
    BASE_URL = os.environ.get("BASE_URL", "http://localhost:8080")

    # 訂單後台密碼(簡單保護)
    ADMIN_PASSWORD = os.environ.get("SHOP_ADMIN_PASSWORD", "admin1234")

    @staticmethod
    def ecpay_endpoint():
        if os.environ.get("ECPAY_ENV", "stage") == "production":
            return "https://payment.ecpay.com.tw/Cashier/AioCheckOut/V5"
        return "https://payment-stage.ecpay.com.tw/Cashier/AioCheckOut/V5"
