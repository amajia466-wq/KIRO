# Amazon Fresh Price Tracker — Telegram Bot

Track Amazon (incl. Amazon Fresh) products on **amazon.in** and get a Telegram alert when the price drops below your threshold.

- Send `/track <amazon_url> <threshold>` to your bot — done.
- Auto-checks prices every 3 hours: **00:00, 09:00, 12:00, 15:00, 18:00, 21:00 IST**.
- Uses the official **Amazon PA-API / Creators API** with a lightweight HTML scraper as a fallback.

---

## 1. Prerequisites

You need three things before running the bot:

### 1.1 Telegram Bot Token
1. Open Telegram, search for **@BotFather**.
2. Send `/newbot`, follow the prompts, and copy the **HTTP API token**.
3. (Optional) Send `/setcommands` to BotFather and paste:
   ```
   start - Show welcome
   track - Track a product: /track <url> <threshold>
   list - Show tracked products
   untrack - Remove by id: /untrack <id>
   check - Force a price check now
   help - Help
   ```

### 1.2 Your Telegram Chat ID
1. Send any message to your new bot.
2. Open `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates` in a browser.
3. Copy the `chat.id` value.

### 1.3 Amazon Associates + API Access (amazon.in)
1. Sign up at <https://affiliate-program.amazon.in/>.
2. Complete profile and get your **Associate Tag** (looks like `yourname-21`).
3. Inside the Associates portal go to **Tools → Product Advertising API** (or **Creators API** if migrated) and **Request Credentials**.
4. Copy your **Access Key** and **Secret Key**.

> ⚠️ **Important:** Amazon Associates India requires you to make **3 qualifying sales within 180 days** to keep API access. For personal use, share your affiliate links occasionally to stay active.
>
> ⚠️ **PA-API was deprecated on 15 May 2026** in favor of the new Amazon Creators API. The `python-amazon-paapi` library has been updated to wrap the new API; the same env-vars work.
>
> ⚠️ **Amazon Fresh items** sometimes don't return prices via the API. The bot automatically falls back to HTML scraping when that happens (controlled by `ENABLE_SCRAPER_FALLBACK`).

---

## 2. Local Setup (test on your PC)

```bash
git clone https://github.com/<you>/KIRO.git
cd KIRO

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# now edit .env and fill in your tokens/keys

python -m src.main
```

You should see:
```
[INFO] main: Bot ready. Send /start in Telegram.
[INFO] scheduler: Scheduler started — runs at hours 0,9,12,15,18,21 IST
```

Open Telegram, message your bot:
```
/start
/track https://www.amazon.in/dp/B0XXXXXXXX 250
/list
/check
```

---

## 3. Run 24/7 in the Cloud

The bot needs to be online for the scheduled checks. Three free options:

### Option A: Railway (easiest — recommended)
1. Push this repo to GitHub.
2. Sign up at <https://railway.app> with GitHub.
3. Click **New Project → Deploy from GitHub repo** → select KIRO.
4. Railway detects the `Procfile` automatically.
5. In **Variables**, paste each line from your `.env` (one var per row).
6. Deploy. The `worker` process runs continuously — that's it.

### Option B: Fly.io (forever-free always-on)
```bash
curl -L https://fly.io/install.sh | sh
fly auth signup
fly launch --no-deploy           # accepts the Dockerfile
fly secrets set TELEGRAM_BOT_TOKEN=... AMAZON_ACCESS_KEY=... \
                AMAZON_SECRET_KEY=... AMAZON_ASSOCIATE_TAG=... \
                TELEGRAM_CHAT_ID=... AMAZON_COUNTRY=IN
fly deploy
```

### Option C: Oracle Cloud Free VM (forever free, harder)
Spin up an Always-Free `VM.Standard.A1.Flex` instance, install Docker, then:
```bash
docker build -t fresh-tracker .
docker run -d --restart=always --env-file .env --name tracker fresh-tracker
```

---

## 4. Project Layout

```
KIRO/
├── src/
│   ├── config.py         # Loads .env
│   ├── db.py             # SQLite (tracker.db)
│   ├── price_fetcher.py  # PA-API + scraper fallback
│   ├── bot.py            # Telegram command handlers
│   ├── scheduler.py      # APScheduler cron (IST)
│   └── main.py           # Entry point
├── Dockerfile            # For Fly.io / Docker hosts
├── Procfile              # For Railway / Render
├── requirements.txt
├── .env.example
└── README.md
```

---

## 5. Bot Commands

| Command | What it does |
|---|---|
| `/start` | Welcome message |
| `/track <url> <price>` | Start tracking; alert when price ≤ threshold |
| `/list` | Show all your tracked products |
| `/untrack <id>` | Stop tracking by id (from `/list`) |
| `/check` | Force a price check immediately |
| `/help` | Help message |

---

## 6. Troubleshooting

- **"Missing required config"** — copy `.env.example` to `.env` and fill in all keys.
- **No price returned** — Amazon Fresh items occasionally don't expose prices through the API. Set `ENABLE_SCRAPER_FALLBACK=true` (default).
- **API quota** — PA-API/Creators API free tier is 1 request/sec, 8,640/day. The bot stays well under this with one product check every 3 hours.
- **Wrong timezone** — the scheduler is hard-coded to `Asia/Kolkata`. Change it in `src/scheduler.py` if you're elsewhere.

---

## 7. Future ideas (not built yet — ask if you want them)

- Price-history chart per product
- Stock availability / "back in stock" alerts
- Multi-user support (already partially in DB schema)
- "Deal of the day" auto-discovery
- Email/WhatsApp notifier alongside Telegram
