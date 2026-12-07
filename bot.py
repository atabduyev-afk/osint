import asyncio
import os
import aiohttp
from aiohttp import web

TOKEN = os.getenv("BOT_TOKEN")
API_URL = f"https://api.telegram.org/bot{TOKEN}"

SOURCES = {
    "telegram": "https://t.me/{u}",
    "github": "https://api.github.com/users/{u}",
    "reddit": "https://www.reddit.com/user/{u}/about.json",
    "tiktok": "https://www.tiktok.com/@{u}",
    "instagram": "https://www.instagram.com/{u}/",
    "twitter": "https://twitter.com/{u}",
    "steam": "https://steamcommunity.com/id/{u}",
    "twitch": "https://www.twitch.tv/{u}",
    "pinterest": "https://www.pinterest.com/{u}/",
    "vk": "https://vk.com/{u}",
}
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

async def send_message(session, chat_id, text):
    url = f"{API_URL}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    try:
        await session.post(url, json=payload, timeout=10)
    except Exception:
        pass

async def check_site(session, name, url):
    try:
        async with session.get(url, headers=HEADERS, allow_redirects=True, timeout=8) as r:
            if name == "telegram":
                text = await r.text()
                return name, "tgme_page_title" in text
            return name, r.status == 200
    except Exception:
        return name, False

async def handle_update(session, update):
    msg = update.get("message", {})
    text = msg.get("text", "")
    chat_id = msg.get("chat", {}).get("id")
    
    if not chat_id or not text:
        return

    if text.startswith("/start"):
        await send_message(session, chat_id, "Пробив по юзернейму.\n\nПиши: <code>/check username</code>")
    
    elif text.startswith("/check"):
        parts = text.split()
        if len(parts) < 2:
            return await send_message(session, chat_id, "Формат: /check <username>")
        
        username = parts[1].lstrip("@")
        await send_message(session, chat_id, f"🔎 Проверяю <code>{username}</code>...")
        
        tasks = [check_site(session, name, url.format(u=username)) for name, url in SOURCES.items()]
        results = await asyncio.gather(*tasks)
        
        found = [n for n, ok in results if ok]
        if found:
            links = "\n".join([f'• <a href="{SOURCES[n].format(u=username)}">{n}</a>' for n in found])
            reply = f"✅ <b>Найдено:</b>\n{links}"
        else:
            reply = "❌ Ничего не найдено."
        
        await send_message(session, chat_id, reply)

async def poll_telegram(session):
    offset = 0
    while True:
        try:
            url = f"{API_URL}/getUpdates"
            async with session.get(url, params={"offset": offset, "timeout": 30}, timeout=35) as r:
                data = await r.json()
                if data.get("ok"):
                    for update in data.get("result", []):
                        offset = update["update_id"] + 1
                        asyncio.create_task(handle_update(session, update))
        except Exception:
            await asyncio.sleep(3)

# --- Фейковый сервер для Render ---
async def handle(request):
    return web.Response(text="Bot is alive")

async def main():
    app = web.Application()
    app.router.add_get('/', handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()

    async with aiohttp.ClientSession() as session:
        await poll_telegram(session)

if __name__ == "__main__":
    asyncio.run(main())
