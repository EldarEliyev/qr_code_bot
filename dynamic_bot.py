import asyncio
import logging
import qrcode
import secrets
from io import BytesIO
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import BufferedInputFile
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
import json

# --- CONFIG ---
with open("dynamic.json", "r") as f:
    config = json.load(f)
TOKEN = config["TOKEN"]

logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN)
dp = Dispatcher()

# --- DATABASE ---
DYNAMIC_QR_DB = {}  # {id: url}


# --- FSM ---
class DynamicQRForm(StatesGroup):
    waiting_for_url = State()


# --- QR GENERATOR ---
def generate_qr(data: str):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=8)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return BufferedInputFile(buffer.read(), filename="dynamic_qr.png")


# --- COMMAND: /dynamicqr ---
@dp.message(Command("dynamicqr"))
async def cmd_dynamic_qr(message: types.Message, state: FSMContext):
    await state.set_state(DynamicQRForm.waiting_for_url)
    await message.answer("➡️ Dinamik QR üçün URL daxil edin:")


# --- PROCESS URL ---
@dp.message(DynamicQRForm.waiting_for_url, F.text)
async def process_dynamic_url(message: types.Message, state: FSMContext):
    url = message.text.strip()

    qr_id = secrets.token_urlsafe(8)
    DYNAMIC_QR_DB[qr_id] = url

    link = f"https://t.me/YourBotUsername?start={qr_id}"
    qr_file = generate_qr(link)

    await message.answer_photo(
        photo=qr_file,
        caption=(
            f"✅ **Dinamik QR Hazırdır!**\n"
            f"🔑 ID: `{qr_id}`\n"
            f"🌐 URL: {url}\n\n"
            f"Skan edən istifadəçi üçün link:\n{link}"
        ),
        parse_mode="Markdown"
    )

    await state.clear()


# --- COMMAND: /redirect ---
@dp.message(Command("redirect"))
async def cmd_redirect(message: types.Message):
    args = message.text.split()

    if len(args) != 3:
        await message.answer("❌ İstifadə: /redirect <id> <yeni_url>")
        return

    qr_id, new_url = args[1], args[2]

    if qr_id not in DYNAMIC_QR_DB:
        await message.answer("❌ Etibarsız ID!")
        return

    DYNAMIC_QR_DB[qr_id] = new_url
    await message.answer(f"✅ URL yeniləndi:\n{new_url}")


# --- START ---
async def main():
    print("Dynamic QR Bot Started...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
