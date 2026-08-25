# 吉品樂活商城(茄紅素)— 後端版 · 綠界金流

> 公司:吉品樂活國際有限公司(LOHASTYLE INTERNATIONAL)
> 商品:吉億蕃茄紅素膠囊 NT$1,680
> 金流:綠界 ECPay(信用卡 / ATM / 超商代碼 / 超商條碼)

---

## 架構

```
GitHub(此專案)→ Railway 自動部署 → 商城上線
                        ↓
                  Supabase(訂單表 shop_orders)
                        ↓
                  綠界 ECPay 金流
```

- 後端:Flask
- 部署:Railway(Dockerfile)
- 資料庫:Supabase(與寺廟系統共用,但訂單存在專屬 `shop_orders` 表,完全分開)
- 金流:綠界 AIO 全方位

---

## 上線步驟

### 1. 上傳到 GitHub
把整個專案內容上傳到一個新的 GitHub repo(例如 `lohastyle-shop`)。

### 2. Supabase 建訂單表
Supabase → SQL Editor → 貼上 `migrations/schema.sql` → Run。

### 3. Railway 建服務
新增 Railway 服務,連到這個 GitHub repo,會用 Dockerfile 自動建置。

### 4. Railway 環境變數
| 變數 | 說明 |
|------|------|
| `DATABASE_URL` | Supabase 連線字串(可用寺廟同一個 Supabase;密碼純英數) |
| `SECRET_KEY` | 一段長亂碼 |
| `BASE_URL` | 這個商城的對外網址,例如 `https://lohastyle-shop-production.up.railway.app`(**很重要**,綠界回傳要用) |
| `SHOP_ADMIN_PASSWORD` | 訂單後台密碼(自訂) |
| `ECPAY_ENV` | `stage`(測試)或 `production`(正式) |
| `ECPAY_MERCHANT_ID` | 綠界商店代號 |
| `ECPAY_HASH_KEY` | 綠界 HashKey(**機密**) |
| `ECPAY_HASH_IV` | 綠界 HashIV(**機密**) |

> 測試階段:`ECPAY_ENV=stage`,並用綠界提供的「測試環境」金鑰(程式已內建一組綠界公用測試金鑰當預設,可先直接測)。
> 正式上線:`ECPAY_ENV=production`,並填入你自己的正式 MerchantID / HashKey / HashIV。

### 5. 綠界後台設定
到綠界廠商後台,把以下「回傳網址」設定為你的 `BASE_URL` + 路徑(若後台需要填):
- 付款結果通知(ReturnURL):`{BASE_URL}/pay/return`
- 其餘 OrderResultURL / PaymentInfoURL 等,程式送單時已一併帶上,綠界會自動使用。

---

## 網址一覽

| 頁面 | 網址 |
|------|------|
| 商城首頁(商品) | `/` |
| 訂單後台 | `/admin`(需密碼登入) |
| 綠界:付款結果通知(伺服器) | `/pay/return` |
| 綠界:ATM/超商取號通知 | `/pay/info` |
| 信用卡付款後導回 | `/pay/result` |
| ATM/超商取號後導回 | `/pay/redirect` |

---

## 測試流程(用綠界測試環境)

1. `ECPAY_ENV=stage`,用內建測試金鑰。
2. 到商城首頁 → 加入購物車 → 結帳 → 填資料 → 送出。
3. 會跳到綠界「測試」付款頁,用綠界提供的測試卡號付款。
4. 付完導回結果頁,訂單後台 `/admin` 應看到訂單狀態變「已付款」。
5. 測 ATM:選 ATM,綠界會給測試虛擬帳號,取號後導回顯示繳費資訊,後台狀態為「待付款」。

> 綠界測試信用卡卡號等,請見綠界官方測試文件。

---

## 待辦 / 未完成
- 正式上線前:換綠界正式金鑰、`ECPAY_ENV=production`、確認 `BASE_URL` 為正式網址。
- Netlify 舊版(純靜態 `lohastyle.netlify.app`)可停用或轉導到本站。
- 之後若接自有網域,把網域指到 Railway 本服務,並更新 `BASE_URL`。
- 商品目前為單一商品(茄紅素);日後要多商品可再擴充。
