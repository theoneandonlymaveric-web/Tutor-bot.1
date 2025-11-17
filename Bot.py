import asyncio
from datetime import datetime, timedelta
import calendar

from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)

TOKEN ="8102980458:AAE5qppMtlZTpt_ndE3mqnL1KT9Obnkd820" 

bot = Bot(TOKEN)
dp = Dispatcher()

# ============================
# ДАННЫЕ
# ============================

subjects = {
    "english": "Английский язык",
    "chemistry": "Химия",
    "russian": "Русский язык",
    "history": "История",
    "math": "Математика",
    "physics": "Физика",
    "biology": "Биология",
    "french": "Французский"
}

teachers = {
    "english": ["Черкашина Ольга", "Ашраф"],
    "chemistry": ["Роман Ефремов", "Александр"],
    "russian": ["Абрамова Кристина"],
    "history": ["Абрамова Кристина"],
    "math": ["Лев", "Демид", "Арина Пиначян"],
    "physics": ["Демид", "Арина Пиначян"],
    "biology": ["Михаил"],
    "french": ["Арина"]
}

prices = {
    "60": "1500₽ — 1 час",
    "90": "2000₽ — 1.5 часа",
    "120": "2500₽ — 2 часа"
}

# ========== ЗАНЯТЫЕ СЛОТЫ =========
# Просто заполняй любую дату любыми занятыми временами
busy_times = {
    "Черкашина Ольга": {
        "20.11.2025": ["12:00", "15:00"]
    }
}

# ========== ХРАНЕНИЕ ЗАПИСИ ДЛЯ НАПОМИНАНИЯ =========
scheduled_lessons = []


# ============================
# START
# ============================

@dp.message(F.text == "/start")
async def start(message: Message):
    kb = InlineKeyboardMarkup()
    for sub_id, name in subjects.items():
        kb.add(InlineKeyboardButton(name, callback_data=f"sub_{sub_id}"))

    await message.answer("Выберите предмет:", reply_markup=kb)


# ============================
# ВЫБОР ПРЕДМЕТА
# ============================

@dp.callback_query(F.data.startswith("sub_"))
async def subject_selected(callback: CallbackQuery):
    subject_id = callback.data.replace("sub_", "")

    kb = InlineKeyboardMarkup()
    for t in teachers[subject_id]:
        kb.add(InlineKeyboardButton(t, callback_data=f"teach_{subject_id}_{t}"))

    await callback.message.answer(
        f"Предмет: {subjects[subject_id]}\nВыберите преподавателя:",
        reply_markup=kb
    )


# ============================
# ВЫБОР ПРЕПОДАВАТЕЛЯ
# ============================

@dp.callback_query(F.data.startswith("teach_"))
async def teacher_selected(callback: CallbackQuery):
    _, subject_id, teacher_name = callback.data.split("_", 2)

    kb = InlineKeyboardMarkup()
    for k, v in prices.items():
        kb.add(InlineKeyboardButton(v, callback_data=f"price_{subject_id}_{teacher_name}_{k}"))

    await callback.message.answer(
        f"Преподаватель: {teacher_name}\nВыберите длительность:",
        reply_markup=kb
    )


# ============================
# КАЛЕНДАРЬ
# ============================

def build_calendar(year, month, subject_id, teacher_name, price_key):
    kb = InlineKeyboardMarkup()

    kb.row(
        InlineKeyboardButton("<<", callback_data=f"cal_prev_{year}_{month}_{subject_id}_{teacher_name}_{price_key}"),
        InlineKeyboardButton(f"{calendar.month_name[month]} {year}", callback_data="none"),
        InlineKeyboardButton(">>", callback_data=f"cal_next_{year}_{month}_{subject_id}_{teacher_name}_{price_key}")
    )

    week_days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    kb.row(*[InlineKeyboardButton(day, callback_data="none") for day in week_days])

    for week in calendar.monthcalendar(year, month):
        row = []
        for day in week:
            if day == 0:
                row.append(InlineKeyboardButton(" ", callback_data="none"))
            else:
                row.append(
                    InlineKeyboardButton(
                        str(day),
                        callback_data=f"day_{year}_{month}_{day}_{subject_id}_{teacher_name}_{price_key}"
                    )
                )
        kb.row(*row)

    return kb


@dp.callback_query(F.data.startswith("price_"))
async def price_selected(callback: CallbackQuery):
    _, subject_id, teacher_name, price_key = callback.data.split("_")
    now = datetime.now()

    kb = build_calendar(now.year, now.month, subject_id, teacher_name, price_key)

    await callback.message.answer(
        f"Цена: {prices[price_key]}\nВыберите дату:",
        reply_markup=kb
    )


# ------------------------------
# ПЕРЕКЛЮЧЕНИЕ МЕСЯЦЕВ
# ------------------------------

@dp.callback_query(F.data.startswith("cal_prev_"))
async def calendar_prev(callback: CallbackQuery):
    _, _, year, month, subject_id, teacher_name, price_key = callback.data.split("_")
    year = int(year)
    month = int(month) - 1
    if month == 0:
        month = 12
        year -= 1

    kb = build_calendar(year, month, subject_id, teacher_name, price_key)
    await callback.message.edit_reply_markup(kb)


@dp.callback_query(F.data.startswith("cal_next_"))
async def calendar_next(callback: CallbackQuery):
    _, _, year, month, subject_id, teacher_name, price_key = callback.data.split("_")
    year = int(year)
    month = int(month) + 1
    if month == 13:
        month = 1
        year += 1

    kb = build_calendar(year, month, subject_id, teacher_name, price_key)
    await callback.message.edit_reply_markup(kb)


# ============================
# ВЫБОР ДНЯ → ПОКАЗ ВРЕМЕНИ
# ============================

@dp.callback_query(F.data.startswith("day_"))
async def select_day(callback: CallbackQuery):
    _, year, month, day, subject_id, teacher_name, price_key = callback.data.split("_")
    date_str = f"{day}.{month}.{year}"

    kb = InlineKeyboardMarkup()

    # генерируем часы
    for hour in range(10, 24):
        time_str = f"{hour:02d}:00"

        # проверяем занято
        if teacher_name in busy_times and date_str in busy_times[teacher_name] \
                and time_str in busy_times[teacher_name][date_str]:
            label = f"{time_str} ❌ Занято"
            cb = "none"
        else:
            label = f"{time_str}"
            cb = f"time_{subject_id}_{teacher_name}_{price_key}_{date_str}_{time_str}"

        kb.add(InlineKeyboardButton(label, callback_data=cb))

    await callback.message.answer(
        f"Дата: {date_str}\nВыберите время:",
        reply_markup=kb
    )


# ============================
# ПОДТВЕРЖДЕНИЕ
# ============================

@dp.callback_query(F.data.startswith("time_"))
async def time_selected(callback: CallbackQuery):
    _, subject_id, teacher_name, price_key, date_str, time_str = callback.data.split("_")

    # сохранение для напоминаний
    start_dt = datetime.strptime(f"{date_str} {time_str}", "%d.%m.%Y %H:%M")
    scheduled_lessons.append((callback.from_user.id, teacher_name, start_dt))

    await callback.message.answer(
        f"✅ Запись подтверждена!\n\n"
        f"Предмет: {subjects[subject_id]}\n"
        f"Преподаватель: {teacher_name}\n"
        f"Длительность: {prices[price_key]}\n"
        f"Дата: {date_str}\n"
        f"Время: {time_str}\n\n"
        f"🔔 Я напомню вам за 1 час до начала."
    )


# ============================
# НАПОМИНАТЕЛЬ (ФОНОМ)
# ============================

async def reminder_loop():
    while True:
        now = datetime.now()

        for record in scheduled_lessons[:]:
            user_id, teacher_name, lesson_time = record

            if now + timedelta(hours=1) >= lesson_time:
                await bot.send_message(
                    user_id,
                    f"🔔 Напоминание!\nЗанятие с преподавателем {teacher_name} "
                    f"начнётся в {lesson_time.strftime('%H:%M')}."
                )
                scheduled_lessons.remove(record)

        await asyncio.sleep(30)


# ============================
# MAIN
# ============================

async def main():
    asyncio.create_task(reminder_loop())
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
