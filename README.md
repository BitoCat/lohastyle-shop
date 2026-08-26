# 吉品樂活商城(茄紅素)— 藍新金流版

> 公司:吉品樂活國際有限公司　商品:吉億蕃茄紅素膠囊 NT$1,680
> 金流:藍新金流 NewebPay(MPG 幕前支付,信用卡 / LINE Pay / Apple Pay / ATM / 超商等)

## 架構
GitHub → Railway 自動部署 → Supabase(訂單表 shop_orders)+ 藍新金流

## Railway 環境變數
| 變數 | 說明 |
|------|------|
| `DATABASE_URL` | Supabase 連線字串(與寺廟共用) |
| `SECRET_KEY` | 一段長亂碼 |
| `BASE_URL` | 商城對外網址(如 https://lohastyle-shop-production.up.railway.app,結尾不加斜線) |
| `SHOP_ADMIN_PASSWORD` | 訂單後台密碼 |
| `NEWEBPAY_ENV` | `test`(測試)/ `production`(正式) |
| `NEWEBPAY_MERCHANT_ID` | 藍新商店代號(MerchantID) |
| `NEWEBPAY_HASH_KEY` | 藍新 HashKey(**機密**,32 碼) |
| `NEWEBPAY_HASH_IV` | 藍新 HashIV(**機密**,16 碼) |

> 測試:`NEWEBPAY_ENV=test`,填入藍新後台「測試環境」的 MerchantID/HashKey/HashIV。
> 正式:`NEWEBPAY_ENV=production`,換成正式環境金鑰。

## 藍新後台需設定
- 啟用要用的支付工具(信用卡、LINE Pay、Apple Pay、ATM、超商…)。
- 通知網址(若後台需填):
  - NotifyURL(付款通知):`{BASE_URL}/pay/notify`
  - ReturnURL(付款導回):`{BASE_URL}/pay/return`
  - (程式送單時已一併帶上這些網址)

## 網址
| 頁面 | 網址 |
|------|------|
| 商城首頁 | `/` |
| 訂單後台 | `/admin` |
| 藍新付款通知(伺服器) | `/pay/notify` |
| 藍新付款導回(瀏覽器) | `/pay/return` |

## 測試流程
1. `NEWEBPAY_ENV=test` + 藍新測試金鑰。
2. 首頁→加入購物車→結帳→送出→跳藍新測試付款頁。
3. 用藍新測試卡號付款→導回顯示付款成功。
4. 訂單後台 `/admin` 看訂單狀態。

## 待辦
- 正式上線:`NEWEBPAY_ENV=production` + 正式金鑰。
- Netlify 舊靜態版可停用。
