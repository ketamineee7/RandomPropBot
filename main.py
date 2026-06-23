import os
import random
import asyncio
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

load_dotenv()

TOKEN = os.getenv('BOT_TOKEN')

if not TOKEN:
    raise ValueError("Токен не найден! Создайте файл .env с BOT_TOKEN=ваш_токен")

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())

def get_main_keyboard():
    buttons = [
        [KeyboardButton(text="🪙 Монетка")],
        [KeyboardButton(text="🎲 Игральный кубик")],
        [KeyboardButton(text="🃏 Случайная карта")],
        [KeyboardButton(text="🔢 Случайное число")],
        [KeyboardButton(text="📝 Случайный элемент из списка")]
    ]
    keyboard = ReplyKeyboardMarkup(
        keyboard=buttons,
        resize_keyboard=True
    )
    return keyboard

class RandomNumberStates(StatesGroup):
    waiting_for_range = State()

class RandomListStates(StatesGroup):
    waiting_for_list = State()

@dp.message(Command("start"))
async def start_command(message: Message):
    welcome_text = """
🎲 *Добро пожаловать в RandomPropBot\!* 🎲

Я помогу вам принять решение или просто развлечься\.
Вот что я умею:

🪙 *Монетка* — орёл или решка
🎲 *Игральный кубик* — число от 1 до 6
🃏 *Карта* — случайная карта из колоды 54 листа
🔢 *Число* — генерация в любом диапазоне
📝 *Список* — выбор случайного элемента

Выберите нужный инструмент на клавиатуре ниже\.
    """
    await message.answer(
        welcome_text,
        parse_mode="MarkdownV2",
        reply_markup=get_main_keyboard()
    )

@dp.message(lambda message: message.text == "🪙 Монетка")
async def coin_toss(message: Message):
    result = random.choice(["Орёл 🦅", "Решка ⚡"])
    await message.answer(f"🪙 *Результат:* {result}", parse_mode="MarkdownV2")

@dp.message(lambda message: message.text == "🎲 Игральный кубик")
async def dice_roll(message: Message):
    result = random.randint(1, 6)
    await message.answer(f"🎲 *Выпало число:* {result}", parse_mode="MarkdownV2")

@dp.message(lambda message: message.text == "🃏 Случайная карта")
async def random_card(message: Message):
    suits = ["♠️", "♥️", "♣️", "♦️"]
    values = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "Валет", "Дама", "Король", "Туз"]
    deck = [f"{value}{suit}" for suit in suits for value in values]
    deck.append("🃏 Джокер")
    deck.append("🃟 Джокер")
    card = random.choice(deck)
    await message.answer(f"🃏 *Вам выпала карта:* {card}", parse_mode="MarkdownV2")

@dp.message(lambda message: message.text == "🔢 Случайное число")
async def random_number_start(message: Message, state: FSMContext):
    await message.answer(
        "🔢 *Введите диапазон чисел*\n\n"
        "Отправьте два числа через пробел или дефис\.\n"
        "Например: `5 20` или `1-100`",
        parse_mode="MarkdownV2"
    )
    await state.set_state(RandomNumberStates.waiting_for_range)

@dp.message(RandomNumberStates.waiting_for_range)
async def process_random_number(message: Message, state: FSMContext):
    try:
        text = message.text
        if " " in text:
            parts = text.split(" ")
            min_val = int(parts[0])
            max_val = int(parts[1])
        elif "-" in text:
            parts = text.split("-")
            min_val = int(parts[0])
            max_val = int(parts[1])
        else:
            raise ValueError("Неверный формат")

        if min_val > max_val:
            min_val, max_val = max_val, min_val

        result = random.randint(min_val, max_val)
        await message.answer(f"🔢 *Случайное число от {min_val} до {max_val}:* {result}", parse_mode="MarkdownV2")
    except (ValueError, IndexError):
        await message.answer(
            "❌ *Ошибка\!*\n\n"
            "Пожалуйста, отправьте два числа через пробел или дефис\.\n"
            "Пример: `10 50` или `1-100`",
            parse_mode="MarkdownV2"
        )
    finally:
        await state.clear()

@dp.message(lambda message: message.text == "📝 Случайный элемент из списка")
async def random_list_start(message: Message, state: FSMContext):
    await message.answer(
        "📝 *Введите список элементов*\n\n"
        "Отправьте элементы через запятую\.\n"
        "Например: `яблоко, груша, апельсин, банан`",
        parse_mode="MarkdownV2"
    )
    await state.set_state(RandomListStates.waiting_for_list)

@dp.message(RandomListStates.waiting_for_list)
async def process_random_list(message: Message, state: FSMContext):
    try:
        text = message.text
        items = [item.strip() for item in text.split(",")]
        items = [item for item in items if item]
        if not items:
            raise ValueError("Список пуст")
        if len(items) == 1:
            await message.answer("⚠️ Вы ввели только один элемент\. Добавьте ещё через запятую\.")
            await state.clear()
            return
        result = random.choice(items)
        await message.answer(f"📝 *Случайный элемент:* {result}", parse_mode="MarkdownV2")
    except Exception:
        await message.answer(
            "❌ *Ошибка\!*\n\n"
            "Пожалуйста, отправьте элементы через запятую\.\n"
            "Пример: `кот, собака, хомяк, попугай`",
            parse_mode="MarkdownV2"
        )
    finally:
        await state.clear()

class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/plain')
        self.end_headers()
        self.wfile.write(b'Bot is running!')

def run_health_server():
    port = int(os.environ.get('PORT', 10000))
    server = HTTPServer(('0.0.0.0', port), HealthHandler)
    server.serve_forever()

async def main():
    thread = threading.Thread(target=run_health_server, daemon=True)
    thread.start()
    print("Health-сервер запущен на порту 10000")
    
    print("Бот RandomPropBot запущен!")
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())