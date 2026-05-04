import re
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import datetime
import pytz

from database import db
from keyboards import get_admin_keyboard, get_main_menu_keyboard
from config import ADMIN_IDS, EMOJI, PHOTOS, MOSCOW_TZ

router = Router()

class SurveyState(StatesGroup):
    question1 = State()
    question2 = State()

class AdminState(StatesGroup):
    waiting_for_profit_user = State()
    waiting_for_profit_service = State()
    waiting_for_profit_amount = State()
    waiting_for_delete_user = State()
    waiting_for_mailing_text = State()
    waiting_for_message_user = State()
    waiting_for_message_text = State()
    waiting_for_block_user = State()
    waiting_for_chat_message = State()

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    user_id = message.from_user.id
    username = message.from_user.username or ""
    full_name = message.from_user.full_name
    
    # Проверка на блокировку
    if db.is_blocked(user_id):
        await message.answer("❌ Ваш аккаунт заблокирован. Обратитесь к администратору.")
        return
    
    # Добавляем пользователя в БД
    db.add_user(user_id, username, full_name)
    user = db.get_user(user_id)
    
    # Если пользователь уже одобрен
    if user and user.get('status') == 'approved':
        await message.answer_photo(
            photo=PHOTOS['profile'],
            caption=f"✨ <b>Добро пожаловать в систему!</b>\n\nВыберите действие:",
            reply_markup=get_main_menu_keyboard(),
            parse_mode="HTML"
        )
        return
    
    # Начинаем анкетирование
    await state.clear()
    
    q1_text = (
        f"<tg-emoji emoji-id=\"{EMOJI['question']}\">❓</tg-emoji> <b>Вопрос 1 из 2</b>\n\n"
        f"<b>Откуда Вы узнали о нашем проекте?</b>\n\n"
        f"<i>Напишите свой ответ:</i>"
    )
    
    await message.answer(q1_text, parse_mode="HTML")
    await state.set_state(SurveyState.question1)

@router.message(SurveyState.question1)
async def survey_q1(message: Message, state: FSMContext):
    answer = message.text.strip()
    
    if len(answer) < 3:
        await message.answer("❌ Пожалуйста, напишите развёрнутый ответ (минимум 3 символа).")
        return
    
    await state.update_data(answer1=answer)
    
    q2_text = (
        f"<tg-emoji emoji-id=\"{EMOJI['question']}\">❓</tg-emoji> <b>Вопрос 2 из 2</b>\n\n"
        f"<b>Есть ли у Вас опыт в данной сфере?</b>\n\n"
        f"<i>Расскажите подробно о своём опыте:</i>"
    )
    
    await message.answer(q2_text, parse_mode="HTML")
    await state.set_state(SurveyState.question2)

@router.message(SurveyState.question2)
async def survey_q2(message: Message, state: FSMContext):
    answer = message.text.strip()
    
    if len(answer) < 5:
        await message.answer("❌ Пожалуйста, напишите развёрнутый ответ (минимум 5 символов).")
        return
    
    data = await state.get_data()
    answer1 = data['answer1']
    answer2 = answer
    
    user_id = message.from_user.id
    username = message.from_user.username or "Нет username"
    full_name = message.from_user.full_name
    
    # Сохраняем анкету
    survey_id = db.save_survey(user_id, answer1, answer2)
    
    # Сообщение пользователю
    waiting_text = (
        f"<tg-emoji emoji-id=\"{EMOJI['waiting']}\">⏳</tg-emoji> <b>Ожидайте решения</b>\n\n"
        f"<i>Ваша анкета в руках у модератора.</i>\n"
        f"Мы свяжемся с вами в ближайшее время!"
    )
    
    await message.answer(waiting_text, parse_mode="HTML")
    
    # Сообщение админам
    admin_text = (
        f"<tg-emoji emoji-id=\"{EMOJI['new_request']}\">📋</tg-emoji> <b>НОВАЯ ЗАЯВКА!</b>\n\n"
        f"👤 <b>Пользователь:</b> <a href='tg://user?id={user_id}'>{full_name}</a>\n"
        f"🆔 <b>ID:</b> <code>{user_id}</code>\n"
        f"📝 <b>Username:</b> @{username}\n\n"
        f"<b>📋 ОТВЕТЫ НА ВОПРОСЫ:</b>\n\n"
        f"<b>1. Откуда узнали?</b>\n{answer1}\n\n"
        f"<b>2. Есть ли опыт?</b>\n{answer2}\n\n"
        f"<i>Нажмите на кнопку ниже, чтобы принять или отклонить заявку:</i>"
    )
    
    for admin_id in ADMIN_IDS:
        try:
            await message.bot.send_message(
                admin_id,
                admin_text,
                parse_mode="HTML",
                reply_markup=get_admin_keyboard(user_id)
            )
        except:
            pass
    
    await state.clear()

@router.callback_query(F.data.startswith("accept_"))
async def accept_survey(callback: CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("⛔ У вас нет прав администратора!", show_alert=True)
        return
    
    # Обновляем статус пользователя
    db.update_user_status(user_id, "approved")
    
    # Обновляем статус анкеты
    survey = db.get_pending_survey(user_id)
    if survey:
        db.update_survey_status(survey['id'], "approved")
    
    # Редактируем сообщение админа
    await callback.message.edit_reply_markup(reply_markup=None)
    new_text = callback.message.html_text + f"\n\n✅ <b>Статус:</b> ПРИНЯТО модератором {callback.from_user.first_name}"
    await callback.message.edit_text(new_text, parse_mode="HTML")
    
    # Отправляем пользователю сообщение
    accept_text = (
        f"<tg-emoji emoji-id=\"{EMOJI['approved']}\">🎉</tg-emoji> <b>Ваша заявка была рассмотрена и принята!</b>\n\n"
        f"Пропишите /start чтобы продолжить"
    )
    
    try:
        await callback.bot.send_message(user_id, accept_text, parse_mode="HTML")
        await callback.answer("✅ Заявка принята!")
    except:
        await callback.answer("✅ Заявка принята, но не удалось уведомить пользователя")

@router.callback_query(F.data.startswith("reject_"))
async def reject_survey(callback: CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("⛔ У вас нет прав администратора!", show_alert=True)
        return
    
    db.update_user_status(user_id, "rejected")
    
    survey = db.get_pending_survey(user_id)
    if survey:
        db.update_survey_status(survey['id'], "rejected")
    
    await callback.message.edit_reply_markup(reply_markup=None)
    new_text = callback.message.html_text + f"\n\n❌ <b>Статус:</b> ОТКЛОНЕНО модератором {callback.from_user.first_name}"
    await callback.message.edit_text(new_text, parse_mode="HTML")
    
    reject_text = (
        f"❌ <b>Ваша заявка была отклонена.</b>\n\n"
        f"Благодарим за проявленный интерес!"
    )
    
    try:
        await callback.bot.send_message(user_id, reject_text, parse_mode="HTML")
    except:
        pass
    
    await callback.answer("❌ Заявка отклонена")