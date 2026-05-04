from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database import db
from config import PHOTOS, EMOJI

router = Router()

@router.callback_query(F.data == "about")
async def about_project(callback: CallbackQuery):
    users = db.get_all_users(status='approved')
    total_profits = sum(u['total_profit'] for u in users)
    total_count = len(users)
    
    text = (
        f"<b>📚 О нашей команде</b>\n\n"
        f"<code>Всего обработано:     {total_count} профитов</code>\n"
        f"<code>Общая сумма профитов: {total_profits:,} RUB</code>\n\n"
        f"<code>Дата открытия:        04.04.2026</code>\n\n"
        f"<b>💸 Выплаты проекта</b>\n\n"
        f"<code>Пополнение криптой:   90%</code>\n"
        f"<code>Пополнение/Прямик:    80%</code>\n"
        f"<code>Поддержка:            75%</code>"
    )
    
    builder = InlineKeyboardBuilder()
    builder.button(text="🏆 Лучшие воркеры", callback_data="top_workers")
    builder.button(text="◀️ В главное меню", callback_data="main_menu")
    builder.adjust(1)
    
    await callback.message.edit_caption(
        caption=text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "top_workers")
async def top_workers(callback: CallbackQuery):
    users = db.get_all_users(status='approved')
    sorted_users = sorted(users, key=lambda x: x['total_profit'], reverse=True)[:10]
    
    lines = []
    for i, u in enumerate(sorted_users, 1):
        name = u.get('fake_name') or u.get('full_name', 'Аноним')
        if u.get('anon_enabled', 0):
            name = "Аноним"
        lines.append(f"<tg-emoji emoji-id=\"{EMOJI['info']}\">🏆</tg-emoji> <a href='tg://user?id={u['user_id']}'>{name}</a> - {u['total_profit']:,} RUB")
    
    total_all = sum(u['total_profit'] for u in users)
    
    text = (
        f"<tg-emoji emoji-id=\"{EMOJI['top']}\">🏆</tg-emoji> <b>Топ воркеров за всё время:</b>\n\n"
        f"{chr(10).join(lines)}\n\n"
        f"<tg-emoji emoji-id=\"{EMOJI['total_profit_icon']}\">💰</tg-emoji> <b>Общий профит:</b> <code>{total_all:,} RUB</code>"
    )
    
    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ Назад", callback_data="about")
    
    await callback.message.edit_caption(
        caption=text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()