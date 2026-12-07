import asyncio
import os
import aiohttp
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message

BOT_TOKEN = os.getenv("BOT_TOKEN", "FILL:token")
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
dp = Dispatcher()

async def check(session: aiohttp.ClientSession, name: str, url: str) -> tuple[str, bool, int]:
    try:
        async with session.get(url, headers=HEADERS, allow_redirects=True,
                               timeout=aiohttp.ClientTimeout(total=8)) as r:
            code = r.status
            if name == "telegram":
                text = await r.text()
                exists = "tgme_page_title" in text
            elif name == "reddit":
                exists = code == 200
            else:
                exists = code == 200
            return name, exists, code
    except Exception:
        return name, False, 0

@dp.message(Command("start"))
async def start(m: Message):
    await m.reply(
        "Пробив по юзернейму.\n\n"
        "/check <username> — проверить по всем источникам\n"
        "/check <username> <site> — один источник\n\n"
        f"Источники: {', '.join(SOURCES)}"
    )

@dp.message(Command("check"))
async def check_handler(m: Message):
    parts = (m.text or "").split()
    if len(parts) < 2:
        return await m.reply("Использование: /check <username> [site]")
    username = parts[1].lstrip("@")

    if len(parts) >= 3:
        site = parts[2].lower()
        if site not in SOURCES:
            return await m.reply(f"Неизвестный источник. Доступно: {', '.join(SOURCES)}")
        targets = {site: SOURCES[site]}
    else:
        targets = SOURCES

    status = await m.reply(f"🔎 Проверяю `{username}` по {len(targets)} источникам...")

    async with aiohttp.ClientSession() as session:
        tasks = [check(session, name, url.format(u=username))
                 for name, url in targets.items()]
        results = await asyncio.gather(*tasks)

    found = [n for n, ok, _ in results if ok]
    missing = [n for n, ok, _ in results if not ok]

    lines = [f"<b>Пробив:</b> <code>{username}</code>\n"]
    if found:
        lines.append("✅ <b>Найдено:</b>")
        for n in found:
            lines.append(f'• <a href="{SOURCES[n].format(u=username)}">{n}</a>')
    if missing:
        lines.append("\n❌ <b>Не найдено:</b> " + ", ".join(missing))

    await status.edit_text("\n".join(lines), parse_mode="HTML",
                           disable_web_page_preview=True)

# --- Фейковый сервер для Render ---
async def handle(request):
    return web.Response(text="Bot is alive")

async def start_web_server():
    app = web.Application()
    app.router.add_get('/', handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()

async def main():
    bot = Bot(BOT_TOKEN)
    asyncio.create_task(start_web_server()) # Запускаем сервер в фоне
    await dp.start_polling(bot)
# -----------------------------------

if __name__ == "__main__":
    asyncio.run(main())
