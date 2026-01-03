import asyncio
import logging
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, types, F
from aiogram.types import LabeledPrice, PreCheckoutQuery
from aiogram.client.default import DefaultBotProperties
from aiogram.webhook.aiohttp_server import SimpleRequestHandler
from aiohttp import web

# <<< BU YERNI O'ZGARTIRING!!! >>>
API_TOKEN = "7659927880:AAHgWnhTmTLIA_Cv65F3EiEIYFj6RdKtHy0"  # BotFatherdan olingan token
CHANNEL_ID = -1002177772382                      # Maxfiy kanal ID (masalan -1002123456789)
PROVIDER_TOKEN = "284685063:TEST:7659927880"      # Test to'lov uchun
# <<< TUgADI >>>

PRICES = {
    "1_oy": {"label": "1 oy premium", "amount": 50000 * 100},
    "3_oy": {"label": "3 oy premium", "amount": 130000 * 100},
    "6_oy": {"label": "6 oy premium", "amount": 240000 * 100},
}

subscriptions = {}

logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
dp = Dispatcher()

@dp.message(F.command == "start")
async def start(message: types.Message):
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="📦 1 oy – 50 000 soʻm", callback_data="pay_1_oy")],
        [types.InlineKeyboardButton(text="📦 3 oy – 130 000 soʻm", callback_data="pay_3_oy")],
        [types.InlineKeyboardButton(text="📦 6 oy – 240 000 soʻm", callback_data="pay_6_oy")],
        [types.InlineKeyboardButton(text="🔄 Obunani tekshirish", callback_data="check")]
    ])
    await message.answer("<b>🎉 Premium kanalga xush kelibsiz!</b>\n\nTanlang:", reply_markup=keyboard)

@dp.callback_query(F.data.startswith("pay_"))
async def process_pay(callback: types.CallbackQuery):
    period = callback.data.split("_")[1] + "_" + callback.data.split("_")[2]
    price = PRICES[period]
    await bot.send_invoice(
        chat_id=callback.from_user.id,
        title="Premium obuna",
        description=price['label'],
        payload=period,
        provider_token=PROVIDER_TOKEN,
        currency="UZS",
        prices=[LabeledPrice(label=price['label'], amount=price['amount'])]
    )
    await callback.answer()

@dp.pre_checkout_query()
async def pre_checkout(pre_checkout: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout.id, ok=True)

@dp.message(F.successful_payment)
async def successful_payment(message: types.Message):
    payload = message.successful_payment.invoice_payload
    days = {"1_oy": 30, "3_oy": 90, "6_oy": 180}[payload]
    expiry = datetime.now() + timedelta(days=days)
    subscriptions[message.from_user.id] = expiry
    try:
        await bot.approve_chat_join_request(CHANNEL_ID, message.from_user.id)
        await message.answer(f"🎉 Toʻlov muvaffaqiyatli! Obuna {days} kunlik.")
    except Exception as e:
        await message.answer("Kanalga qoʻshishda xato boʻldi.")

@dp.callback_query(F.data == "check")
async def check(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if user_id in subscriptions and subscriptions[user_id] > datetime.now():
        await callback.message.answer("✅ Obuna faol!")
    else:
        await callback.message.answer("❌ Obuna yoʻq yoki muddati tugagan.")
    await callback.answer()

async def check_expirations():
    while True:
        await asyncio.sleep(600)
        now = datetime.now()
        for uid, exp in list(subscriptions.items()):
            if exp < now:
                try:
                    await bot.ban_chat_member(CHANNEL_ID, uid)
                    del subscriptions[uid]
                    await bot.send_message(uid, "❌ Obuna muddati tugadi.")
                except:
                    pass

async def on_startup(app):
    # Bu yerni Render deploy qilgandan keyin toʻldiramiz
    webhook_url = "https://your-bot-name.onrender.com/webhook"
    await bot.set_webhook(webhook_url)
    asyncio.create_task(check_expirations())

async def main():
    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")
    app.on_startup.append(on_startup)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 8080)
    await site.start()
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
