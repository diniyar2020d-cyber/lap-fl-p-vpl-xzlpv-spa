from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import db
from keyboards import get_admin_panel_keyboard, get_services_keyboard, get_back_keyboard
from config import ADMIN_IDS, EMOJI, PHOTOS, CHANNEL_ID, WORKERS_CHAT_ID

router = Router()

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

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

@router.message(lambda message: message.text and message.text.startswith("/admin"))
async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ У вас нет доступа к админ-панели!")
        return
    
    await message.answer_photo(
        photo=PHOTOS['profile'],
        caption="<b>🔧 Админ-панель</b>\n\nВыберите действие:",
        reply_markup=get_admin_panel_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "admin_give_profit")
async def admin_give_profit_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    
    await state.set_state(AdminState.waiting_for_profit_user)
    await callback.message.answer("💰 Введите Telegram ID пользователя, которому нужно выдать профит:")
    await callback.answer()

@router.message(AdminState.waiting_for_profit_user)
async def admin_give_profit_user(message: Message, state: FSMContext):
    try:
        user_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите корректный ID (только цифры)!")
        return
    
    user = db.get_user(user_id)
    if not user or user.get('status') != 'approved':
        await message.answer("❌ Пользователь не найден или не прошёл анкетирование!")
        return
    
    await state.update_data(user_id=user_id)
    await state.set_state(AdminState.waiting_for_profit_service)
    
    await message.answer("🎯 Теперь выберите сервис:", reply_markup=get_services_keyboard())

@router.callback_query(F.data.startswith("service_"))
async def admin_give_profit_service(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    
    service_map = {
        "nft": "🖼️ НФТ",
        "escort": "💎 Эскорт",
        "pryamik": "🏦 Прямик",
        "trade": "📊 Трейдинг"
    }
    
    service_key = callback.data.split("_")[1]
    service_name = service_map.get(service_key, "Неизвестно")
    
    await state.update_data(service=service_name)
    await state.set_state(AdminState.waiting_for_profit_amount)
    
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(f"💰 Введите сумму профита для сервиса <b>{service_name}</b>:", parse_mode="HTML")
    await callback.answer()

@router.message(AdminState.waiting_for_profit_amount)
async def admin_give_profit_amount(message: Message, state: FSMContext):
    try:
        amount = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите сумму (только цифры)!")
        return
    
    if amount <= 0:
        await message.answer("❌ Сумма должна быть больше 0!")
        return
    
    data = await state.get_data()
    user_id = data['user_id']
    service = data['service']
    
    # Проверяем комиссию комьюнити
    user = db.get_user(user_id)
    community = db.get_user_community(user_id)
    commission = community['commission_percent'] if community else 0
    commission_amount = int(amount * commission / 100) if commission > 0 else 0
    
    # Добавляем профит
    db.add_profit(user_id, amount, service, commission_amount)
    
    # Проверяем дуо-ворк
    duo_partner = db.get_duo_partner(user_id)
    duo_partner_amount = 0
    if duo_partner:
        from config import DUO_WORK_PERCENT
        duo_partner_amount = int((amount - commission_amount) * DUO_WORK_PERCENT / 100)
        user_amount = (amount - commission_amount) - duo_partner_amount
        # Корректируем основной профит
        db.add_profit(duo_partner, duo_partner_amount, f"{service} (Дуо)", 0)
        await message.bot.send_message(
            duo_partner,
            f"🤝 <b>Дуо-Ворк</b>\n\nПартнёр получил профит, ваша доля: {duo_partner_amount:,} RUB",
            parse_mode="HTML"
        )
    
    # Проверяем наставника
    mentor = db.get_mentor(user_id)
    mentor_amount = 0
    if mentor:
        mentor_amount = int((amount - commission_amount) * 5 / 100)
        db.add_profit(mentor['user_id'], mentor_amount, f"{service} (Наставник)", 0)
        await message.bot.send_message(
            mentor['user_id'],
            f"⭐ <b>Наставник</b>\n\nВаш воркер получил профит!\nВаше вознаграждение: {mentor_amount:,} RUB",
            parse_mode="HTML"
        )
    
    # Выбираем фото для уведомления
    if amount < 25000:
        photo = PHOTOS['small_profit']
    elif amount < 50000:
        photo = PHOTOS['medium_profit']
    else:
        photo = PHOTOS['large_profit']
    
    # Имя для отображения
    display_name = user.get('fake_name') or user.get('full_name')
    if user.get('anon_enabled', 0):
        display_name = "Анонимный"
    
    # Отправка в канал
    channel_text = (
        f"<b>✨ Новое пополнение!</b>\n\n"
        f"<i>Сервис: {service}</i>\n"
        f"<i>Воркер: {display_name}</i>\n"
        f"<i>Депозит: {amount:,} ₽</i>"
    )
    
    if mentor_amount > 0:
        channel_text += f"\n\n⭐ <i>Наставник: {mentor.get('fake_name') or mentor.get('full_name')}</i>"
    
    try:
        await message.bot.send_photo(CHANNEL_ID, photo=photo, caption=channel_text, parse_mode="HTML")
    except:
        pass
    
    # Уведомление пользователя
    user_text = (
        f"<tg-emoji emoji-id=\"{EMOJI['congrats']}\">🎉</tg-emoji> <b>ПОЗДРАВЛЯЕМ С ПОПОЛНЕНИЕМ!</b>\n\n"
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['direction']}\">📌</tg-emoji> <b>Направление:</b></blockquote> <i>{service}</i>\n\n"
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['balance']}\">💰</tg-emoji> <b>Сумма:</b></blockquote> <i>{amount:,} RUB</i>"
    )
    
    if commission > 0:
        user_text += f"\n\n<i>Комиссия комьюнити ({commission}%): -{commission_amount:,} RUB</i>"
    
    if duo_partner_amount > 0:
        user_text += f"\n\n<i>Доля партнёра (50%): -{duo_partner_amount:,} RUB</i>"
    
    if mentor_amount > 0:
        user_text += f"\n\n<i>Комиссия наставника (5%): -{mentor_amount:,} RUB</i>"
    
    try:
        await message.bot.send_message(user_id, user_text, parse_mode="HTML")
    except:
        pass
    
    await message.answer(f"✅ Профит успешно выдан!\nПользователь: {user_id}\nСумма: {amount:,} RUB\nКомиссия: {commission_amount:,} RUB")
    await state.clear()

@router.callback_query(F.data == "admin_delete_profit")
async def admin_delete_profit_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    
    await state.set_state(AdminState.waiting_for_delete_user)
    await callback.message.answer("🗑️ Введите Telegram ID пользователя, у которого нужно удалить последний профит:")
    await callback.answer()

@router.message(AdminState.waiting_for_delete_user)
async def admin_delete_profit_user(message: Message, state: FSMContext):
    try:
        user_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите корректный ID!")
        return
    
    amount, service = db.delete_last_profit(user_id)
    
    if amount:
        await message.answer(f"✅ Последний профит пользователя {user_id} удалён!\nСумма: {amount:,} RUB\nСервис: {service}")
    else:
        await message.answer(f"❌ У пользователя {user_id} нет профитов для удаления!")
    
    await state.clear()

@router.callback_query(F.data == "admin_mailing")
async def admin_mailing_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    
    await state.set_state(AdminState.waiting_for_mailing_text)
    await callback.message.answer("📢 Введите текст для рассылки всем пользователям:")
    await callback.answer()

@router.message(AdminState.waiting_for_mailing_text)
async def admin_mailing_send(message: Message, state: FSMContext):
    text = message.text
    
    users = db.get_all_users(status='approved')
    success = 0
    fail = 0
    
    await message.answer(f"📢 Начинаю рассылку для {len(users)} пользователей...")
    
    for user in users:
        try:
            await message.bot.send_message(user['user_id'], text, parse_mode="HTML")
            success += 1
        except:
            fail += 1
    
    await message.answer(f"✅ Рассылка завершена!\nДоставлено: {success}\nНе доставлено: {fail}")
    await state.clear()

@router.callback_query(F.data == "admin_message_worker")
async def admin_message_worker_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    
    await state.set_state(AdminState.waiting_for_message_user)
    await callback.message.answer("💬 Введите ID пользователя:")
    await callback.answer()

@router.message(AdminState.waiting_for_message_user)
async def admin_message_worker_user(message: Message, state: FSMContext):
    try:
        user_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите корректный ID!")
        return
    
    user = db.get_user(user_id)
    if not user:
        await message.answer("❌ Пользователь не найден!")
        return
    
    await state.update_data(msg_user_id=user_id)
    await state.set_state(AdminState.waiting_for_message_text)
    await message.answer("✏️ Введите текст сообщения для этого пользователя:")

@router.message(AdminState.waiting_for_message_text)
async def admin_message_worker_send(message: Message, state: FSMContext):
    data = await state.get_data()
    user_id = data['msg_user_id']
    text = message.text
    
    try:
        await message.bot.send_message(
            user_id,
            f"📩 <b>Сообщение от администратора:</b>\n\n{text}",
            parse_mode="HTML"
        )
        await message.answer(f"✅ Сообщение отправлено пользователю {user_id}")
    except Exception as e:
        await message.answer(f"❌ Не удалось отправить сообщение: {str(e)}")
    
    await state.clear()

@router.callback_query(F.data == "admin_online_today")
async def admin_online_today(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    
    online = db.get_today_users_count()
    new = db.get_today_new_users()
    
    await callback.message.answer(
        f"📊 <b>Статистика за сегодня:</b>\n\n"
        f"👥 Онлайн сегодня: {online}\n"
        f"🆕 Новых за сегодня: {new}",
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "admin_users_count")
async def admin_users_count(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    
    total = db.get_total_users_count()
    await callback.message.answer(f"👥 <b>Всего пользователей:</b> {total}", parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "admin_block_user")
async def admin_block_user_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    
    await state.set_state(AdminState.waiting_for_block_user)
    await callback.message.answer("🔒 Введите ID пользователя для блокировки:")
    await callback.answer()

@router.message(AdminState.waiting_for_block_user)
async def admin_block_user_execute(message: Message, state: FSMContext):
    try:
        user_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите корректный ID!")
        return
    
    db.block_user(user_id)
    await message.answer(f"✅ Пользователь {user_id} заблокирован!")
    
    try:
        await message.bot.send_message(user_id, "❌ <b>Ваш аккаунт был заблокирован администратором.</b>", parse_mode="HTML")
    except:
        pass
    
    await state.clear()

@router.callback_query(F.data == "admin_chat_send")
async def admin_chat_send_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    
    await state.set_state(AdminState.waiting_for_chat_message)
    await callback.message.answer("💬 Введите сообщение для отправки в чат воркеров:")
    await callback.answer()

@router.message(AdminState.waiting_for_chat_message)
async def admin_chat_send_execute(message: Message, state: FSMContext):
    text = message.text
    
    try:
        await message.bot.send_message(
            WORKERS_CHAT_ID,
            f"📢 <b>Сообщение от администрации:</b>\n\n{text}",
            parse_mode="HTML"
        )
        await message.answer("✅ Сообщение отправлено в чат воркеров!")
    except Exception as e:
        await message.answer(f"❌ Не удалось отправить сообщение: {str(e)}")
    
    await state.clear()

@router.callback_query(F.data == "admin_cancel")
async def admin_cancel(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.delete()
    await callback.answer("❌ Отменено")