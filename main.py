import asyncio, logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
import config as C, http_client, proxy, webserver, antisleep, weekly, storage
from harvest import bootstrap, supervisor, revalidate, upgrade
import handlers_user, handlers_admin, callbacks

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("main")

async def swap(bot):
    p = proxy.stable()
    if not p: return
    try:
        old = bot.session
        bot.session = AiohttpSession(proxy=p)
        await old.close()
    except Exception as e:
        log.warning("swap: %s", e)

async def main():
    if not C.BOT_TOKEN: raise SystemExit("BOT_TOKEN missing")
    log.info("admins=%s owner=%s", C.ADMIN_IDS, C.OWNER or "—")
    if not C.ADMIN_IDS and not C.OWNER:
        log.warning("ADMIN_ID aur OWNER dono khali — pehla /start admin banega")
    await webserver.start()
    asyncio.create_task(proxy.ensure())
    bot = Bot(C.BOT_TOKEN, session=AiohttpSession(proxy=proxy.stable()),
              default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(handlers_user.router)
    dp.include_router(handlers_admin.router)
    dp.include_router(callbacks.router)
    log.info("up as @%s", (await bot.get_me()).username)
    asyncio.create_task(webserver.watchdog())
    asyncio.create_task(antisleep.loop(bot))
    asyncio.create_task(proxy.health_loop())
    asyncio.create_task(proxy.rotate_loop(lambda: swap(bot)))
    asyncio.create_task(supervisor())
    asyncio.create_task(revalidate())
    asyncio.create_task(upgrade())
    asyncio.create_task(weekly.loop(bot))
    log.info("bootstrap...")
    log.info("pool: %d", await bootstrap(3, 90))
    while True:
        try:
            await dp.start_polling(bot, drop_pending_updates=True)
        except Exception as e:
            log.warning("polling crash: %s", e)
            await asyncio.sleep(10)

if __name__ == "__main__":
    asyncio.run(main())