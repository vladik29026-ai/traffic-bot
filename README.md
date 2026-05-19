# 🤖 TrafficBot — Бот для отбивания конверсий

Бот принимает постбэки от партнёрок и мгновенно пишет тебе в Telegram.

---

## ШАГ 1 — Создай Telegram-бота

1. Открой @BotFather в Telegram
2. Напиши `/newbot`
3. Придумай имя и username (например `mytraffic_bot`)
4. Скопируй **BOT_TOKEN** (выглядит как `7123456789:AAF...`)

---

## ШАГ 2 — Узнай свой Chat ID

1. Напиши своему боту любое сообщение
2. Открой в браузере:
   ```
   https://api.telegram.org/bot<BOT_TOKEN>/getUpdates
   ```
3. Найди `"chat":{"id": XXXXXXXX}` — это твой **CHAT_ID**

---

## ШАГ 3 — Задеплой на Railway (бесплатно)

1. Зарегистрируйся на https://railway.app (через GitHub)
2. Нажми **New Project → Deploy from GitHub repo**
3. Загрузи файлы этой папки в GitHub-репозиторий (или используй Railway CLI)
4. В Railway перейди в **Variables** и добавь:

   | Переменная         | Значение                    |
   |--------------------|-----------------------------|
   | `BOT_TOKEN`        | токен от BotFather          |
   | `CHAT_ID`          | твой chat id (число)        |
   | `POSTBACK_SECRET`  | любое секретное слово       |

5. Railway автоматически задеплоит и даст тебе URL вида:
   ```
   https://your-app.up.railway.app
   ```

---

## ШАГ 4 — Настрой постбэк в партнёрке

В личном кабинете партнёрки укажи постбэк URL:

```
https://your-app.up.railway.app/postback?secret=ТВОЙ_СЕКРЕТ&campaign={campaign_id}&offer={offer_id}&payout={payout}&currency={currency}&status={status}&click_id={click_id}&geo={country}
```

### Примеры под популярные партнёрки:

**Affise:**
```
https://your-app.up.railway.app/postback?secret=СЕКРЕТ&campaign={campaign_id}&offer={offer_name}&payout={payout}&status={status}&click_id={clickid}&geo={country}
```

**Binom / Keitaro (трекер):**
```
https://your-app.up.railway.app/postback?secret=СЕКРЕТ&campaign={campaign_name}&payout={payout}&status={status}&click_id={subid}&geo={country}&source={source}
```

**Вручную (тест):**
```
https://your-app.up.railway.app/postback?secret=СЕКРЕТ&campaign=FB_iGaming&offer=Casino&payout=25&geo=RU&status=approved
```

---

## Доступные эндпоинты

| URL | Описание |
|-----|----------|
| `GET/POST /postback` | Принимает конверсии от партнёрок |
| `GET /stats` | Сводка в браузере |
| `GET /tg_stats` | Отправить сводку в Telegram |
| `GET /health` | Проверка что бот живой |

---

## Что приходит в Telegram

```
✅ Новая конверсия #42

💰 Выплата: 25.00 USD
📢 Кампания: FB_iGaming_RU
🎯 Оффер: Casino CPA
🌍 ГЕО: RU
📡 Источник: facebook
🆔 Click ID: abc123xyz
🕐 Время: 18.05.2025 14:32 UTC
```

---

## Локальный запуск (для теста)

```bash
pip install -r requirements.txt

export BOT_TOKEN="токен"
export CHAT_ID="chat_id"
export POSTBACK_SECRET="mysecret"

python main.py
```

Тест постбэка:
```bash
curl "http://localhost:5000/postback?secret=mysecret&campaign=test&payout=10&geo=RU&status=approved"
```
