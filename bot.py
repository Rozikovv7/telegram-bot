import asyncio
import json
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandStart
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from aiogram.exceptions import TelegramNetworkError, TelegramRetryAfter, TelegramConflictError

# 🔧 Токен бота
TOKEN = "8558576502:AAGVVSid62cGjxW4qEzinkn0Gs4WzmPvVtI"

# Логирование
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler("bot.log", encoding="utf-8"), logging.StreamHandler()]
)

bot = Bot(token=TOKEN)
dp = Dispatcher()

# JSON файл для хранения номеров
USERS_FILE = "users.json"

# Загрузка номеров при старте
try:
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        user_phones = json.load(f)
        logging.info(f"Загружено {len(user_phones)} номеров из {USERS_FILE}")
except FileNotFoundError:
    user_phones = {}
    logging.info(f"{USERS_FILE} не найден, создаём новый файл.")

# Кнопка для отправки номера
request_contact_kb = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="📱 Отправить свой номер", request_contact=True)]],
    resize_keyboard=True,
    one_time_keyboard=True
)

# ID администратора
ADMIN_ID = 5145514058  # <- твой Telegram user_id

# Функция сохранения JSON
def save_users():
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(user_phones, f, ensure_ascii=False, indent=4)
    logging.info(f"Сохранено {len(user_phones)} номеров в {USERS_FILE}")

# -----------------------------
# Обработчики команд
# -----------------------------

# /start
@dp.message(CommandStart())
async def start_handler(message: types.Message):
    if str(message.from_user.id) in user_phones:
        await message.answer("Привет! 👋 Ты уже отправил свой номер. Можешь писать сообщения.")
    else:
        await message.answer(
            "Привет! 👋 Чтобы продолжить, пожалуйста, отправь свой номер телефона:",
            reply_markup=request_contact_kb
        )

# /list для администратора
@dp.message(Command("list"))
async def list_users(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ У тебя нет прав на просмотр всех номеров.")
        logging.warning(f"Пользователь {message.from_user.id} пытался использовать /list")
        return

    if not user_phones:
        await message.answer("Список номеров пуст.")
        return

    items = list(user_phones.items())
    page_size = 20
    for i in range(0, len(items), page_size):
        chunk = items[i:i + page_size]
        response = "📱 Список всех пользователей:\n\n"
        for user_id, phone in chunk:
            response += f"ID: {user_id} - {phone}\n"
        await message.answer(response)

    logging.info(f"Администратор {ADMIN_ID} запросил список пользователей.")

# /test для проверки работы
@dp.message(Command("test"))
async def test_command(message: types.Message):
    await message.answer("Бот получил команду /test ✅")

# -----------------------------
# Получение контакта
# -----------------------------
@dp.message(F.contact)
async def contact_handler(message: types.Message):
    contact = message.contact
    if contact.user_id == message.from_user.id:
        user_phones[str(message.from_user.id)] = contact.phone_number
        save_users()
        logging.info(f"Добавлен номер: {contact.phone_number} от пользователя {message.from_user.id}")
        await message.answer(
            "Спасибо! ✅ Теперь можешь писать сообщения.",
            reply_markup=ReplyKeyboardRemove()
        )
    else:
        await message.answer("Пожалуйста, отправь свой собственный номер, а не чужой.")
        logging.warning(f"Пользователь {message.from_user.id} пытался отправить чужой контакт.")

# -----------------------------
# Универсальный обработчик сообщений
# -----------------------------
@dp.message()
async def echo_handler(message: types.Message):
    if str(message.from_user.id) not in user_phones:
        await message.answer(
            "Сначала отправь свой номер телефона 📱",
            reply_markup=request_contact_kb
        )
    else:
        await message.answer(f"Ты написал: {message.text}")

# -----------------------------
# Основной цикл с автопереподключением
# -----------------------------
async def start_bot():
    while True:
        try:
            logging.info("🚀 Бот запущен и ожидает сообщений...")
            await dp.start_polling(bot)
        except (TelegramNetworkError, TelegramRetryAfter):
            logging.warning("⚠️ Потеряно соединение. Повторная попытка через 5 секунд...")
            await asyncio.sleep(5)
        except TelegramConflictError:
            logging.warning("⚠️ Обнаружен активный webhook. Удаляем...")
            await bot.delete_webhook(drop_pending_updates=True)
        except Exception as e:
            logging.error(f"❌ Неизвестная ошибка: {e}")
            await asyncio.sleep(5)

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await start_bot()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("🛑 Бот остановлен пользователем.")
