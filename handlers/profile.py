from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
import aiohttp
from datetime import datetime
import pytz

from database import db
from keyboards import get_profile_keyboard, get_back_keyboard
from config import EMOJI, PHOTOS, MOSCOW_TZ

router = Router()

def format_number(num: int) -> str:
    """Форматирует число с пробелами"""
    return f"{num:,}".replace(",", " ")

@router.callback_query(F.data == "profile")
async def show_profile(callback: CallbackQuery):
    user = db.get_user(callback.from_user.id)
    
    if not user or user.get('status') != 'approved':
        await callback.answer("❌ Вы не прошли анкетирование!", show_alert=True)
        return
    
    # Получаем аватар пользователя
    avatar_url = None
    try:
        bot_token = callback.bot.token
        async with aiohttp.ClientSession() as session:
            url = f"https://api.telegram.org/bot{bot_token}/getUserProfilePhotos?user_id={callback.from_user.id}&limit=1"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get('ok') and data['result']['total_count'] > 0:
                    file_id = data['result']['photos'][0][0]['file_id']
                    avatar_url = file_id
    except:
        pass
    
    # Рассчитываем дни в команде
    join_date = datetime.fromisoformat(user['join_date'])
    days_in_team = (datetime.now(pytz.timezone(MOSCOW_TZ)) - join_date).days
    
    # Получаем наставника
    mentor_name = "Нету"
    if user.get('mentor_id'):
        mentor = db.get_user(user['mentor_id'])
        if mentor:
            mentor_name = mentor.get('fake_name') or mentor.get('full_name', 'Наставник')
    
    avg_profit = user['total_profit'] // user['profits_count'] if user['profits_count'] > 0 else 0
    
    profile_text = (
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['profile']}\">👤</tg-emoji> <b>Профиль</b></blockquote>\n\n"
        f"<code>Ваш айди:          {user['user_id']}</code>\n"
        f"<code>Код от сервисов:   {user['service_code']}</code>\n"
        f"<code>Статус:           Воркер</code>\n"
        f"<code>Уровень:          {user['level']}/5</code>\n"
        f"<code>В команде:        {days_in_team} дней</code>\n"
        f"<code>Наставник:        {mentor_name}</code>\n\n"
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['balance']}\">💰</tg-emoji> <b>Баланс</b></blockquote>\n\n"
        f"<code>Активные:         {format_number(user['active_balance'])} руб.</code>\n"
        f"<code>Ожидает выплаты:  {format_number(user['waiting_payout'])} руб.</code>\n\n"
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['stats']}\">📊</tg-emoji> <b>Статистика</b></blockquote>\n\n"
        f"<code>Количество профитов: {user['profits_count']} шт.</code>\n"
        f"<code>Сумма профитов:      {format_number(user['total_profit'])} RUB</code>\n"
        f"<code>Средний профит:      {format_number(avg_profit)} RUB</code>"
    )
    
    # Отправляем с фото
    if avatar_url:
        try:
            await callback.message.delete()
            await callback.message.answer_photo(
                photo=avatar_url,
                caption=profile_text,
                reply_markup=get_profile_keyboard(),
                parse_mode="HTML"
            )
        except:
            await callback.message.edit_caption(
                caption=profile_text,
                reply_markup=get_profile_keyboard(),
                parse_mode="HTML"
            )
    else:
        await callback.message.edit_caption(
            caption=profile_text,
            reply_markup=get_profile_keyboard(),
            parse_mode="HTML"
        )
    
    await callback.answer()

@router.callback_query(F.data == "my_profits")
async def show_my_profits(callback: CallbackQuery):
    user = db.get_user(callback.from_user.id)
    
    if not user or user.get('status') != 'approved':
        await callback.answer("❌ Вы не прошли анкетирование!", show_alert=True)
        return
    
    profits = db.get_last_profits(callback.from_user.id, 5)
    
    if not profits:
        profits_text = "📭 <b>У вас нет ни одного профита</b>"
        keyboard = get_back_keyboard("profile")
    else:
        profits_list = "\n".join([f"<code>{date} - {format_number(amount)} RUB ({service})</code>" for date, amount, service in profits])
        profits_text = f"<b>📊 Последние 5 профитов:</b>\n\n{profits_list}"
        keyboard = get_back_keyboard("profile")
    
    await callback.message.edit_caption(
        caption=profits_text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    await callback.answer()