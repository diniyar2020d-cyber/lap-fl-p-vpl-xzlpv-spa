import re
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import db
from keyboards import get_settings_keyboard, get_anon_keyboard, get_back_keyboard
from config import EMOJI, PHOTOS, ADMIN_IDS, MIN_FAKE_NAME_LENGTH, MAX_FAKE_NAME_LENGTH, MAX_DESCRIPTION_LENGTH

router = Router()

class SettingsState(StatesGroup):
    waiting_for_fakename = State()
    waiting_for_description = State()
    waiting_for_logchat = State()
    waiting_for_wallet = State()
    waiting_for_mirror_token = State()
    waiting_for_duo_user_id = State()

@router.callback_query(F.data == "settings")
async def show_settings(callback: CallbackQuery):
    user = db.get_user(callback.from_user.id)
    
    if not user or user.get('status') != 'approved':
        await callback.answer("❌ Вы не прошли анкетирование!", show_alert=True)
        return
    
    settings_text = (
        f"<tg-emoji emoji-id=\"{EMOJI['crypto']}\">⚙️</tg-emoji> <b>Настройки профиля</b>\n\n"
        f"Выберите раздел для настройки:"
    )
    
    await callback.message.edit_caption(
        caption=settings_text,
        reply_markup=get_settings_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "settings_anon")
async def settings_anon(callback: CallbackQuery):
    user = db.get_user(callback.from_user.id)
    current = bool(user.get('anon_enabled', 0))
    
    anon_text = (
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['anon']}\">🎭</tg-emoji> <b>Анонимность</b></blockquote>\n\n"
        f"<code>Статус:         {'✅ Включена' if current else '❌ Выключена'}</code>\n\n"
        f"<b>В канале профитов ваш ник будет отображаться как «Анонимный»</b>"
    )
    
    await callback.message.edit_caption(
        caption=anon_text,
        reply_markup=get_anon_keyboard(current),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "settings_anon_toggle")
async def toggle_anon(callback: CallbackQuery):
    user = db.get_user(callback.from_user.id)
    new_status = 0 if user.get('anon_enabled', 0) else 1
    db.update_anon(callback.from_user.id, new_status)
    await settings_anon(callback)

@router.callback_query(F.data == "settings_fakename")
async def settings_fakename(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SettingsState.waiting_for_fakename)
    
    fakename_text = (
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['tag']}\">🏷️</tg-emoji> <b>Настройка кастомного тега</b></blockquote>\n\n"
        f"<i>Пожалуйста, отправьте новое значение тега в следующем сообщении</i>\n\n"
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['tag']}\">📋</tg-emoji> <b>Требования к тегу</b></blockquote>\n\n"
        f"<b>• Длина от {MIN_FAKE_NAME_LENGTH} до {MAX_FAKE_NAME_LENGTH} символов\n"
        f"• Без ссылок на внешние ресурсы\n"
        f"• Без Telegram упоминаний\n"
        f"• Без пробелов</b>"
    )
    
    await callback.message.edit_caption(
        caption=fakename_text,
        reply_markup=get_back_keyboard("settings"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(SettingsState.waiting_for_fakename)
async def set_fakename(message: Message, state: FSMContext):
    fakename = message.text.strip()
    
    # Проверка требований
    if len(fakename) < MIN_FAKE_NAME_LENGTH or len(fakename) > MAX_FAKE_NAME_LENGTH:
        await message.answer(f"❌ Длина тега должна быть от {MIN_FAKE_NAME_LENGTH} до {MAX_FAKE_NAME_LENGTH} символов!")
        return
    
    if ' ' in fakename:
        await message.answer("❌ Тег не должен содержать пробелов!")
        return
    
    if '@' in fakename or 't.me' in fakename or 'http' in fakename:
        await message.answer("❌ Тег не должен содержать ссылки или упоминания!")
        return
    
    db.update_fake_name(message.from_user.id, fakename)
    await message.answer(f"✅ Фейк нейм успешно установлен: <code>{fakename}</code>", parse_mode="HTML")
    await state.clear()

@router.callback_query(F.data == "settings_description")
async def settings_description(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SettingsState.waiting_for_description)
    
    desc_text = (
        f"<b>✏️ Изменение описания воркера</b>\n\n"
        f"Введите новое описание воркера (не более {MAX_DESCRIPTION_LENGTH} символов).\n"
        f"Данный текст будет отображаться при переходе в Ваш профиль."
    )
    
    await callback.message.edit_caption(
        caption=desc_text,
        reply_markup=get_back_keyboard("settings"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(SettingsState.waiting_for_description)
async def set_description(message: Message, state: FSMContext):
    description = message.text.strip()
    
    if len(description) > MAX_DESCRIPTION_LENGTH:
        await message.answer(f"❌ Описание не должно превышать {MAX_DESCRIPTION_LENGTH} символов!")
        return
    
    db.update_description(message.from_user.id, description)
    await message.answer("✅ Описание успешно обновлено!")
    await state.clear()

@router.callback_query(F.data == "settings_logchat")
async def settings_logchat(callback: CallbackQuery):
    logchat_text = (
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['log_chat']}\">📋</tg-emoji> <b>Создание лог-чата</b></blockquote>\n\n"
        f"<b>В лог-чат будут приходить все логи клиентов из всех активных сервисов</b>\n\n"
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['help']}\">❓</tg-emoji> <b>Как использовать</b></blockquote>\n\n"
        f"<b>Добавьте бота в чат и используйте команду /logChat</b>"
    )
    
    await callback.message.edit_caption(
        caption=logchat_text,
        reply_markup=get_back_keyboard("settings"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(Command("logChat"))
async def setup_log_chat(message: Message):
    user = db.get_user(message.from_user.id)
    if not user or user.get('status') != 'approved':
        await message.answer("❌ У вас нет доступа!")
        return
    
    # Проверяем, что бот админ в чате
    try:
        chat_member = await message.bot.get_chat_member(message.chat.id, message.bot.id)
        if chat_member.status not in ['administrator', 'creator']:
            await message.answer("❌ Бот должен быть администратором чата!")
            return
    except:
        await message.answer("❌ Не удалось проверить права бота в чате!")
        return
    
    db.update_log_chat(message.from_user.id, message.chat.id)
    await message.answer(f"✅ Лог-чат успешно установлен!\nЧат ID: <code>{message.chat.id}</code>", parse_mode="HTML")

@router.callback_query(F.data == "settings_wallet")
async def settings_wallet(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SettingsState.waiting_for_wallet)
    
    wallet_text = (
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['crypto']}\">💰</tg-emoji> <b>Выплаты на крипто-кошелек</b></blockquote>\n\n"
        f"<b>Вы можете получать выплаты Ваших профитов прямо на Ваш крипто-кошелек!</b>\n\n"
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['help']}\">❓</tg-emoji> <b>Как установить</b></blockquote>\n\n"
        f"<i>Отправьте адрес вашего кошелька (USDT BEP20 на BNB Smart Chain, USDT TRC20 на TRON или USDT TON) в следующем сообщении</i>"
    )
    
    await callback.message.edit_caption(
        caption=wallet_text,
        reply_markup=get_back_keyboard("settings"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(SettingsState.waiting_for_wallet)
async def set_wallet(message: Message, state: FSMContext):
    wallet = message.text.strip()
    
    # Простая проверка на формат крипто-кошелька
    if len(wallet) < 30 or len(wallet) > 50:
        await message.answer("❌ Неверный формат кошелька!")
        return
    
    db.update_wallet(message.from_user.id, wallet)
    await message.answer(f"✅ Кошелек успешно привязан!\n<code>{wallet}</code>", parse_mode="HTML")
    await state.clear()

@router.callback_query(F.data == "settings_duo")
async def settings_duo(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SettingsState.waiting_for_duo_user_id)
    
    duo_text = (
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['crypto']}\">🤝</tg-emoji> <b>Дуо-Ворк</b></blockquote>\n\n"
        f"<b>Вы можете делить свои профиты с другими пользователями, чтобы они автоматически получали установленный процент от ваших профитов</b>\n\n"
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['help']}\">❓</tg-emoji> <b>Как использовать</b></blockquote>\n\n"
        f"<i>Отправьте Telegram ID пользователя в следующем сообщении, чтобы закрепить его за Вами</i>"
    )
    
    await callback.message.edit_caption(
        caption=duo_text,
        reply_markup=get_back_keyboard("settings"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(SettingsState.waiting_for_duo_user_id)
async def set_duo_partner(message: Message, state: FSMContext):
    try:
        partner_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите корректный Telegram ID (только цифры)!")
        return
    
    if partner_id == message.from_user.id:
        await message.answer("❌ Вы не можете добавить самого себя в Дуо-Ворк!")
        return
    
    partner = db.get_user(partner_id)
    if not partner or partner.get('status') != 'approved':
        await message.answer("❌ Пользователь с таким ID не найден или не прошёл анкетирование!")
        return
    
    # Отправляем запрос партнёру
    duo_text = (
        f"<b>🤝 Приглашение в Дуо-Ворк</b>\n\n"
        f"Пользователь: <a href='tg://user?id={message.from_user.id}'>{message.from_user.full_name}</a>\n"
        f"Приглашает Вас в Дуо-Ворк\n\n"
        f"<i>⚠️ Внимание: После соглашения Ваши профиты будут делиться на 50% между Вами, будьте внимательны если Вы его не знаете, то просто откажитесь</i>"
    )
    
    from keyboards import get_duo_work_keyboard
    await message.bot.send_message(
        partner_id,
        duo_text,
        parse_mode="HTML",
        reply_markup=get_duo_work_keyboard(message.from_user.id, message.from_user.full_name)
    )
    
    await message.answer("✅ Запрос на Дуо-Ворк отправлен! Ожидайте ответа партнёра.")
    await state.clear()

@router.callback_query(F.data.startswith("duo_accept_"))
async def duo_accept(callback: CallbackQuery):
    partner_id = int(callback.data.split("_")[2])
    
    db.add_duo_work(callback.from_user.id, partner_id)
    
    await callback.message.edit_reply_markup(reply_markup=None)
    new_text = callback.message.html_text + "\n\n✅ <b>Вы приняли приглашение! Теперь ваши профиты будут делиться 50/50</b>"
    await callback.message.edit_text(new_text, parse_mode="HTML")
    
    await callback.bot.send_message(
        partner_id,
        f"✅ <b>Пользователь {callback.from_user.full_name} принял ваше приглашение в Дуо-Ворк!</b>\n\nТеперь ваши профиты будут делиться 50/50"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("duo_reject_"))
async def duo_reject(callback: CallbackQuery):
    partner_id = int(callback.data.split("_")[2])
    
    await callback.message.edit_reply_markup(reply_markup=None)
    new_text = callback.message.html_text + "\n\n❌ <b>Вы отклонили приглашение</b>"
    await callback.message.edit_text(new_text, parse_mode="HTML")
    
    await callback.bot.send_message(
        partner_id,
        f"❌ <b>Пользователь {callback.from_user.full_name} отклонил ваше приглашение в Дуо-Ворк</b>"
    )
    await callback.answer()

@router.callback_query(F.data == "settings_mirror")
async def settings_mirror(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SettingsState.waiting_for_mirror_token)
    
    mirror_text = (
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['help']}\">🪞</tg-emoji> <b>Зеркало основного бота</b></blockquote>\n\n"
        f"<b>У вас нет установленных зеркал</b>\n\n"
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['help']}\">❓</tg-emoji> <b>Как установить</b></blockquote>\n\n"
        f"<i>Отправьте токен для основного бота в следующем сообщении</i>"
    )
    
    await callback.message.edit_caption(
        caption=mirror_text,
        reply_markup=get_back_keyboard("settings"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(SettingsState.waiting_for_mirror_token)
async def set_mirror_token(message: Message, state: FSMContext):
    token = message.text.strip()
    
    # Простая проверка формата токена
    if len(token) < 15 or not token.count(':') == 1:
        await message.answer("❌ Неверный формат токена! Токен должен быть получен у @BotFather")
        return
    
    db.save_mirror_token(message.from_user.id, token)
    await message.answer(f"✅ Зеркало успешно создано!\nТокен сохранён. Бот-зеркало будет работать с тем же функционалом.")
    await state.clear()