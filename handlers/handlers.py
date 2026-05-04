from .start import router as start_router
from .profile import router as profile_router
from .pryamik import router as pryamik_router
from .community import router as community_router
from .settings import router as settings_router
from .admin import router as admin_router
from .about import router as about_router
from .mentors import router as mentors_router
from .check import router as check_router
from .nft import router as nft_router
from .trade import router as trade_router
from .escort import router as escort_router
from .main_menu import router as main_menu_router

routers = [
    start_router,
    profile_router,
    pryamik_router,
    community_router,
    settings_router,
    admin_router,
    about_router,
    mentors_router,
    check_router,
    nft_router,
    trade_router,
    escort_router,
    main_menu_router
]
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import db
from keyboards import get_admin_keyboard, get_main_menu_keyboard
from config import ADMIN_IDS, EMOJI, PHOTOS

router = Router()

class SurveyState(StatesGroup):
    question1 = State()
    question2 = State()

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    user_id = message.from_user.id
    
    if db.is_blocked(user_id):
        await message.answer("❌ Ваш аккаунт заблокирован. Обратитесь к администратору.")
        return
    
    db.add_user(user_id, message.from_user.username or "", message.from_user.full_name)
    user = db.get_user(user_id)
    
    if user and user.get('status') == 'approved':
        await message.answer_photo(
            photo=PHOTOS['profile'],
            caption="✨ <b>Добро пожаловать в систему!</b>\n\nВыберите действие:",
            reply_markup=get_main_menu_keyboard(),
            parse_mode="HTML"
        )
        return
    
    await state.clear()
    await message.answer(
        f"<tg-emoji emoji-id=\"{EMOJI['question']}\">❓</tg-emoji> <b>Вопрос 1 из 2</b>\n\n"
        f"<b>Откуда Вы узнали о нашем проекте?</b>\n\n<i>Напишите свой ответ:</i>",
        parse_mode="HTML"
    )
    await state.set_state(SurveyState.question1)

@router.message(SurveyState.question1)
async def survey_q1(message: Message, state: FSMContext):
    if len(message.text.strip()) < 3:
        await message.answer("❌ Пожалуйста, напишите развёрнутый ответ (минимум 3 символа).")
        return
    
    await state.update_data(answer1=message.text.strip())
    await message.answer(
        f"<tg-emoji emoji-id=\"{EMOJI['question']}\">❓</tg-emoji> <b>Вопрос 2 из 2</b>\n\n"
        f"<b>Есть ли у Вас опыт в данной сфере?</b>\n\n<i>Расскажите подробно:</i>",
        parse_mode="HTML"
    )
    await state.set_state(SurveyState.question2)

@router.message(SurveyState.question2)
async def survey_q2(message: Message, state: FSMContext):
    if len(message.text.strip()) < 5:
        await message.answer("❌ Пожалуйста, напишите развёрнутый ответ (минимум 5 символов).")
        return
    
    data = await state.get_data()
    answer1 = data['answer1']
    answer2 = message.text.strip()
    
    user_id = message.from_user.id
    db.save_survey(user_id, answer1, answer2)
    
    await message.answer(
        f"<tg-emoji emoji-id=\"{EMOJI['waiting']}\">⏳</tg-emoji> <b>Ожидайте решения</b>\n\n"
        f"<i>Ваша анкета в руках у модератора.</i>",
        parse_mode="HTML"
    )
    
    admin_text = (
        f"<tg-emoji emoji-id=\"{EMOJI['new_request']}\">📋</tg-emoji> <b>НОВАЯ ЗАЯВКА!</b>\n\n"
        f"👤 <b>Пользователь:</b> <a href='tg://user?id={user_id}'>{message.from_user.full_name}</a>\n"
        f"🆔 <b>ID:</b> <code>{user_id}</code>\n"
        f"📝 <b>Username:</b> @{message.from_user.username or 'нет'}\n\n"
        f"<b>1. Откуда узнали?</b>\n{answer1}\n\n"
        f"<b>2. Есть ли опыт?</b>\n{answer2}"
    )
    
    for admin_id in ADMIN_IDS:
        try:
            await message.bot.send_message(admin_id, admin_text, parse_mode="HTML", reply_markup=get_admin_keyboard(user_id))
        except:
            pass
    
    await state.clear()

@router.callback_query(F.data.startswith("accept_"))
async def accept_survey(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("⛔ Нет прав!", show_alert=True)
        return
    
    user_id = int(callback.data.split("_")[1])
    db.update_user_status(user_id, "approved")
    
    survey = db.get_pending_survey(user_id)
    if survey:
        db.update_survey_status(survey['id'], "approved")
    
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.edit_text(callback.message.html_text + f"\n\n✅ <b>Статус:</b> ПРИНЯТО", parse_mode="HTML")
    
    await callback.bot.send_message(
        user_id,
        f"<tg-emoji emoji-id=\"{EMOJI['approved']}\">🎉</tg-emoji> <b>Ваша заявка принята!</b>\n\nПропишите /start чтобы продолжить",
        parse_mode="HTML"
    )
    await callback.answer("✅ Заявка принята!")

@router.callback_query(F.data.startswith("reject_"))
async def reject_survey(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("⛔ Нет прав!", show_alert=True)
        return
    
    user_id = int(callback.data.split("_")[1])
    db.update_user_status(user_id, "rejected")
    
    survey = db.get_pending_survey(user_id)
    if survey:
        db.update_survey_status(survey['id'], "rejected")
    
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.edit_text(callback.message.html_text + f"\n\n❌ <b>Статус:</b> ОТКЛОНЕНО", parse_mode="HTML")
    await callback.answer("❌ Заявка отклонена")
    from aiogram import Router, F
from aiogram.types import CallbackQuery
from datetime import datetime
import pytz

from database import db
from keyboards import get_profile_keyboard, get_back_keyboard
from config import EMOJI, PHOTOS, MOSCOW_TZ

router = Router()

def format_num(num: int) -> str:
    return f"{num:,}".replace(",", " ")

@router.callback_query(F.data == "profile")
async def show_profile(callback: CallbackQuery):
    user = db.get_user(callback.from_user.id)
    if not user or user.get('status') != 'approved':
        await callback.answer("❌ Вы не прошли анкетирование!", show_alert=True)
        return
    
    join_date = datetime.fromisoformat(user['join_date'])
    days = (datetime.now(pytz.timezone(MOSCOW_TZ)) - join_date).days
    
    mentor_name = "Нету"
    if user.get('mentor_id'):
        mentor = db.get_user(user['mentor_id'])
        if mentor:
            mentor_name = mentor.get('fake_name') or mentor.get('full_name', 'Наставник')
    
    avg = user['total_profit'] // user['profits_count'] if user['profits_count'] > 0 else 0
    
    text = (
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['profile']}\">👤</tg-emoji> <b>Профиль</b></blockquote>\n\n"
        f"<code>Ваш айди:          {user['user_id']}</code>\n"
        f"<code>Код от сервисов:   {user['service_code']}</code>\n"
        f"<code>Статус:           Воркер</code>\n"
        f"<code>Уровень:          {user['level']}/5</code>\n"
        f"<code>В команде:        {days} дней</code>\n"
        f"<code>Наставник:        {mentor_name}</code>\n\n"
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['balance']}\">💰</tg-emoji> <b>Баланс</b></blockquote>\n\n"
        f"<code>Активные:         {format_num(user['active_balance'])} руб.</code>\n"
        f"<code>Ожидает выплаты:  {format_num(user['waiting_payout'])} руб.</code>\n\n"
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['stats']}\">📊</tg-emoji> <b>Статистика</b></blockquote>\n\n"
        f"<code>Количество профитов: {user['profits_count']} шт.</code>\n"
        f"<code>Сумма профитов:      {format_num(user['total_profit'])} RUB</code>\n"
        f"<code>Средний профит:      {format_num(avg)} RUB</code>"
    )
    
    try:
        await callback.message.edit_caption(caption=text, reply_markup=get_profile_keyboard(), parse_mode="HTML")
    except:
        await callback.message.edit_text(caption=text, reply_markup=get_profile_keyboard(), parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "my_profits")
async def show_my_profits(callback: CallbackQuery):
    profits = db.get_last_profits(callback.from_user.id, 5)
    
    if not profits:
        text = "📭 <b>У вас нет ни одного профита</b>"
    else:
        lines = "\n".join([f"<code>{date} - {format_num(amount)} RUB ({service})</code>" for date, amount, service in profits])
        text = f"<b>📊 Последние 5 профитов:</b>\n\n{lines}"
    
    await callback.message.edit_caption(caption=text, reply_markup=get_back_keyboard("profile"), parse_mode="HTML")
    await callback.answer()
    from aiogram import Router, F
from aiogram.types import CallbackQuery

from keyboards import get_main_menu_keyboard
from config import PHOTOS

router = Router()

@router.callback_query(F.data == "main_menu")
async def main_menu(callback: CallbackQuery):
    await callback.message.edit_caption(
        caption="✨ <b>Добро пожаловать в систему!</b>\n\nВыберите действие:",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()
    from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import db
from keyboards import get_pryamik_currency_keyboard, get_pryamik_action_keyboard, get_back_keyboard
from config import EMOJI, MIN_PR_YAMIK_AMOUNT, FIN_DEPARTMENT_IDS, ADMIN_IDS

router = Router()

class PryamikState(StatesGroup):
    waiting_for_amount = State()

@router.callback_query(F.data == "pryamik")
async def pryamik_start(callback: CallbackQuery):
    await callback.message.edit_caption(
        caption=f"<blockquote><tg-emoji emoji-id=\"{EMOJI['pryamik']}\">💸</tg-emoji> <b>Выберите валюту для прямика</b></blockquote>\n\n"
                f"<i>Вы можете получить реквизиты по нужной вам валюте, выбрав ее на клавиатуре</i>",
        reply_markup=get_pryamik_currency_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("pryamik_"))
async def pryamik_currency(callback: CallbackQuery, state: FSMContext):
    currency = callback.data.split("_")[1]
    region = "🇷🇺 Россия" if currency == "rub" else "🇺🇦 Украина"
    await state.update_data(currency=currency, region=region)
    
    has_card = False  # В реальном проекте проверять наличие карт
    
    if has_card:
        await state.set_state(PryamikState.waiting_for_amount)
        await callback.message.edit_caption(
            caption=f"<blockquote><tg-emoji emoji-id=\"{EMOJI['pryamik']}\">💸</tg-emoji> <b>Прямой перевод</b></blockquote>\n\n"
                    f"<b>Регион: {region}</b>\n\n"
                    f"<tg-emoji emoji-id=\"{EMOJI['pryamik']}\">💰</tg-emoji> <b>Отправьте сумму:</b>\n"
                    f"<i>Минимальная сумма: {MIN_PR_YAMIK_AMOUNT} RUB</i>",
            reply_markup=get_back_keyboard("pryamik"),
            parse_mode="HTML"
        )
    else:
        await callback.message.edit_caption(
            caption=f"<blockquote><tg-emoji emoji-id=\"{EMOJI['pryamik']}\">💸</tg-emoji> <b>Прямой перевод</b></blockquote>\n\n"
                    f"<b>Регион: {region}</b>\n\n"
                    f"⚠️ <b>На данный момент карты выдаются вручную, нажмите на кнопку \"Фин отдел\"</b>",
            reply_markup=get_pryamik_action_keyboard(),
            parse_mode="HTML"
        )
    await callback.answer()

@router.message(PryamikState.waiting_for_amount)
async def pryamik_amount(message: Message, state: FSMContext):
    try:
        amount = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите корректную сумму (только цифры)!")
        return
    
    if amount < MIN_PR_YAMIK_AMOUNT:
        await message.answer(f"❌ Минимальная сумма: {MIN_PR_YAMIK_AMOUNT} RUB")
        return
    
    data = await state.get_data()
    
    await message.answer(f"✅ Запрос на сумму {amount} RUB в регионе {data['region']} отправлен! Ожидайте реквизиты.")
    
    fin_text = (
        f"<b>💸 ЗАПРОС НА ПРЯМИК</b>\n\n"
        f"👤 Пользователь: <a href='tg://user?id={message.from_user.id}'>{message.from_user.full_name}</a>\n"
        f"🆔 ID: <code>{message.from_user.id}</code>\n"
        f"💰 Сумма: {amount} RUB\n"
        f"🌍 Регион: {data['region']}"
    )
    
    for fin_id in FIN_DEPARTMENT_IDS + ADMIN_IDS:
        try:
            await message.bot.send_message(fin_id, fin_text, parse_mode="HTML")
        except:
            pass
    
    await state.clear()
    from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import db
from keyboards import get_admin_panel_keyboard, get_services_keyboard
from config import ADMIN_IDS, PHOTOS, CHANNEL_ID, WORKERS_CHAT_ID, EMOJI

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

@router.message(lambda m: m.text and m.text.startswith("/admin"))
async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ Нет доступа!")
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
    await callback.message.answer("💰 Введите Telegram ID пользователя:")
    await callback.answer()

@router.message(AdminState.waiting_for_profit_user)
async def admin_give_profit_user(message: Message, state: FSMContext):
    try:
        user_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите корректный ID!")
        return
    
    user = db.get_user(user_id)
    if not user or user.get('status') != 'approved':
        await message.answer("❌ Пользователь не найден!")
        return
    
    await state.update_data(user_id=user_id)
    await state.set_state(AdminState.waiting_for_profit_service)
    await message.answer("🎯 Выберите сервис:", reply_markup=get_services_keyboard())

@router.callback_query(F.data.startswith("service_"))
async def admin_give_profit_service(callback: CallbackQuery, state: FSMContext):
    service_map = {"nft": "🖼️ НФТ", "escort": "💎 Эскорт", "pryamik": "🏦 Прямик", "trade": "📊 Трейдинг"}
    service = service_map.get(callback.data.split("_")[1], "Неизвестно")
    
    await state.update_data(service=service)
    await state.set_state(AdminState.waiting_for_profit_amount)
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(f"💰 Введите сумму для <b>{service}</b>:", parse_mode="HTML")
    await callback.answer()

@router.message(AdminState.waiting_for_profit_amount)
async def admin_give_profit_amount(message: Message, state: FSMContext):
    try:
        amount = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите число!")
        return
    
    data = await state.get_data()
    user_id = data['user_id']
    service = data['service']
    user = db.get_user(user_id)
    
    # Комиссия комьюнити
    community = db.get_user_community(user_id)
    commission = community['commission_percent'] if community else 0
    commission_amount = int(amount * commission / 100)
    
    db.add_profit(user_id, amount, service, commission_amount)
    
    # Выбор фото
    if amount < 25000:
        photo = PHOTOS['small_profit']
    elif amount < 50000:
        photo = PHOTOS['medium_profit']
    else:
        photo = PHOTOS['large_profit']
    
    display_name = user.get('fake_name') or user.get('full_name')
    if user.get('anon_enabled', 0):
        display_name = "Анонимный"
    
    # В канал
    await message.bot.send_photo(
        CHANNEL_ID,
        photo=photo,
        caption=f"<b>✨ Новое пополнение!</b>\n\n"
                f"<i>Сервис: {service}</i>\n"
                f"<i>Воркер: {display_name}</i>\n"
                f"<i>Депозит: {amount:,} ₽</i>",
        parse_mode="HTML"
    )
    
    # Пользователю
    await message.bot.send_message(
        user_id,
        f"<tg-emoji emoji-id=\"{EMOJI['congrats']}\">🎉</tg-emoji> <b>ПОЗДРАВЛЯЕМ!</b>\n\n"
        f"<b>Направление:</b> {service}\n"
        f"<b>Сумма:</b> {amount:,} RUB",
        parse_mode="HTML"
    )
    
    await message.answer(f"✅ Профит выдан!\nПользователь: {user_id}\nСумма: {amount:,} RUB")
    await state.clear()

@router.callback_query(F.data == "admin_delete_profit")
async def admin_delete_profit_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    await state.set_state(AdminState.waiting_for_delete_user)
    await callback.message.answer("🗑️ Введите ID пользователя:")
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
        await message.answer(f"✅ Удалён профит {amount:,} RUB ({service}) у {user_id}")
    else:
        await message.answer(f"❌ У {user_id} нет профитов")
    await state.clear()

@router.callback_query(F.data == "admin_mailing")
async def admin_mailing_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    await state.set_state(AdminState.waiting_for_mailing_text)
    await callback.message.answer("📢 Введите текст рассылки:")
    await callback.answer()

@router.message(AdminState.waiting_for_mailing_text)
async def admin_mailing_send(message: Message, state: FSMContext):
    text = message.text
    users = db.get_all_users(status='approved')
    success = 0
    
    await message.answer(f"📢 Начинаю рассылку {len(users)} пользователям...")
    
    for user in users:
        try:
            await message.bot.send_message(user['user_id'], text, parse_mode="HTML")
            success += 1
        except:
            pass
    
    await message.answer(f"✅ Рассылка завершена! Доставлено: {success}")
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
    await message.answer("✏️ Введите текст сообщения:")

@router.message(AdminState.waiting_for_message_text)
async def admin_message_worker_send(message: Message, state: FSMContext):
    data = await state.get_data()
    user_id = data['msg_user_id']
    
    try:
        await message.bot.send_message(user_id, f"📩 <b>Сообщение от администратора:</b>\n\n{message.text}", parse_mode="HTML")
        await message.answer(f"✅ Сообщение отправлено пользователю {user_id}")
    except:
        await message.answer(f"❌ Не удалось отправить сообщение {user_id}")
    
    await state.clear()

@router.callback_query(F.data == "admin_online_today")
async def admin_online_today(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    
    online = db.get_today_users_count()
    new = db.get_today_new_users()
    
    await callback.message.answer(f"📊 <b>Статистика за сегодня:</b>\n\n"
                                  f"👥 Онлайн: {online}\n"
                                  f"🆕 Новых: {new}", parse_mode="HTML")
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
        await message.bot.send_message(user_id, "❌ Ваш аккаунт был заблокирован администратором.")
    except:
        pass
    
    await state.clear()

@router.callback_query(F.data == "admin_chat_send")
async def admin_chat_send_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    await state.set_state(AdminState.waiting_for_chat_message)
    await callback.message.answer("💬 Введите сообщение для чата воркеров:")
    await callback.answer()

@router.message(AdminState.waiting_for_chat_message)
async def admin_chat_send_execute(message: Message, state: FSMContext):
    try:
        await message.bot.send_message(WORKERS_CHAT_ID, f"📢 <b>Сообщение от администрации:</b>\n\n{message.text}", parse_mode="HTML")
        await message.answer("✅ Сообщение отправлено в чат воркеров!")
    except:
        await message.answer("❌ Не удалось отправить сообщение в чат")
    
    await state.clear()

@router.callback_query(F.data == "admin_cancel")
async def admin_cancel(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.delete()
    await callback.answer("Отменено")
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
    builder.button(text="◀️ В меню", callback_data="main_menu")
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
    # handlers/nft.py
from aiogram import Router, F
from aiogram.types import CallbackQuery
from keyboards import get_back_keyboard

router = Router()

@router.callback_query(F.data == "nft")
async def nft_section(callback: CallbackQuery):
    await callback.message.edit_caption(
        caption="🖼️ <b>НФТ раздел</b>\n\nЗдесь будут ваши НФТ и возможности для трейдинга.",
        reply_markup=get_back_keyboard("main_menu"),
        parse_mode="HTML"
    )
    await callback.answer()
    # handlers/trade.py
from aiogram import Router, F
from aiogram.types import CallbackQuery
from keyboards import get_back_keyboard

router = Router()

@router.callback_query(F.data == "trade")
async def trade_section(callback: CallbackQuery):
    await callback.message.edit_caption(
        caption="📊 <b>Трейд раздел</b>\n\nТоргуйте и зарабатывайте вместе с нами!",
        reply_markup=get_back_keyboard("main_menu"),
        parse_mode="HTML"
    )
    await callback.answer()
    # handlers/escort.py
from aiogram import Router, F
from aiogram.types import CallbackQuery
from keyboards import get_back_keyboard

router = Router()

@router.callback_query(F.data == "escort")
async def escort_section(callback: CallbackQuery):
    await callback.message.edit_caption(
        caption="💎 <b>Эскорт раздел</b>\n\nЭлитные услуги и сопровождение.",
        reply_markup=get_back_keyboard("main_menu"),
        parse_mode="HTML"
    )
    await callback.answer()
    from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import db
from keyboards import get_mentors_list_keyboard, get_back_keyboard
from config import EMOJI

router = Router()

class MentorState(StatesGroup):
    waiting_for_confirm = State()

@router.callback_query(F.data == "mentors")
async def mentors_list(callback: CallbackQuery):
    users = db.get_all_users(status='approved')
    mentors = [u for u in users if u.get('total_profit', 0) > 10000][:10]  # Пример: наставники с профитом >10k
    
    if not mentors:
        await callback.message.edit_caption(
            caption="⭐ <b>Наставники</b>\n\nПока нет доступных наставников.",
            reply_markup=get_back_keyboard("main_menu"),
            parse_mode="HTML"
        )
    else:
        await callback.message.edit_caption(
            caption="⭐ <b>Выберите наставника:</b>",
            reply_markup=get_mentors_list_keyboard(mentors),
            parse_mode="HTML"
        )
    await callback.answer()

@router.callback_query(F.data.startswith("mentor_select_"))
async def mentor_select(callback: CallbackQuery, state: FSMContext):
    mentor_id = int(callback.data.split("_")[2])
    mentor = db.get_user(mentor_id)
    
    if not mentor:
        await callback.answer("❌ Наставник не найден!", show_alert=True)
        return
    
    await state.update_data(mentor_id=mentor_id)
    await state.set_state(MentorState.waiting_for_confirm)
    
    await callback.message.edit_caption(
        caption=f"⭐ <b>Наставник: {mentor.get('fake_name') or mentor.get('full_name')}</b>\n\n"
                f"📊 Профит наставника: {mentor['total_profit']:,} RUB\n"
                f"📈 Количество профитов: {mentor['profits_count']}\n\n"
                f"<i>Комиссия наставника: 5% с каждого вашего профита</i>\n\n"
                f"Подтвердите выбор:",
        reply_markup=get_back_keyboard("mentors"),
        parse_mode="HTML"
    )
    await callback.answer()
    from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import db
from keyboards import get_check_services_keyboard, get_back_keyboard
from config import FIN_DEPARTMENT_IDS, ADMIN_IDS

router = Router()

class CheckState(StatesGroup):
    waiting_for_service = State()
    waiting_for_photo = State()

@router.callback_query(F.data == "send_check")
async def send_check_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(CheckState.waiting_for_service)
    await callback.message.edit_caption(
        caption="📝 <b>Выберите направление перевода:</b>",
        reply_markup=get_check_services_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("check_"))
async def send_check_service(callback: CallbackQuery, state: FSMContext):
    service = callback.data.split("_")[1]
    service_map = {"nft": "🖼️ НФТ", "escort": "💎 Эскорт", "pryamik": "🏦 Прямик", "trade": "📊 Трейдинг"}
    
    await state.update_data(service=service_map.get(service, "Неизвестно"))
    await state.set_state(CheckState.waiting_for_photo)
    
    await callback.message.edit_caption(
        caption="📎 <b>Отправьте фото или PDF чека:</b>",
        reply_markup=get_back_keyboard("main_menu"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(CheckState.waiting_for_photo, F.photo | F.document)
async def send_check_photo(message: Message, state: FSMContext):
    data = await state.get_data()
    service = data['service']
    
    if message.photo:
        file_id = message.photo[-1].file_id
    else:
        file_id = message.document.file_id
    
    db.save_check_request(message.from_user.id, service, file_id)
    
    # Отправка фин отделу
    fin_text = (
        f"📋 <b>НОВЫЙ ЧЕК НА ПРОВЕРКУ</b>\n\n"
        f"👤 Пользователь: <a href='tg://user?id={message.from_user.id}'>{message.from_user.full_name}</a>\n"
        f"🆔 ID: <code>{message.from_user.id}</code>\n"
        f"💼 Сервис: {service}"
    )
    
    for fin_id in FIN_DEPARTMENT_IDS + ADMIN_IDS:
        try:
            if message.photo:
                await message.bot.send_photo(fin_id, photo=file_id, caption=fin_text, parse_mode="HTML")
            else:
                await message.bot.send_document(fin_id, document=file_id, caption=fin_text, parse_mode="HTML")
        except:
            pass
    
    await message.answer("✅ Чек отправлен на проверку! Ожидайте ответа.")
    await state.clear()
    from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import db
from keyboards import get_settings_keyboard, get_anon_keyboard, get_back_keyboard
from config import EMOJI, PHOTOS, MIN_FAKE_NAME_LENGTH, MAX_FAKE_NAME_LENGTH, MAX_DESCRIPTION_LENGTH

router = Router()

class SettingsState(StatesGroup):
    waiting_for_fakename = State()
    waiting_for_description = State()
    waiting_for_wallet = State()
    waiting_for_mirror_token = State()
    waiting_for_duo_user_id = State()

@router.callback_query(F.data == "settings")
async def show_settings(callback: CallbackQuery):
    await callback.message.edit_caption(
        caption=f"<tg-emoji emoji-id=\"{EMOJI['crypto']}\">⚙️</tg-emoji> <b>Настройки профиля</b>\n\nВыберите раздел:",
        reply_markup=get_settings_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "settings_anon")
async def settings_anon(callback: CallbackQuery):
    user = db.get_user(callback.from_user.id)
    current = bool(user.get('anon_enabled', 0))
    
    await callback.message.edit_caption(
        caption=f"<blockquote><tg-emoji emoji-id=\"{EMOJI['anon']}\">🎭</tg-emoji> <b>Анонимность</b></blockquote>\n\n"
                f"<code>Статус:         {'✅ Включена' if current else '❌ Выключена'}</code>\n\n"
                f"<b>В канале профитов ваш ник будет отображаться как «Анонимный»</b>",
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
    await callback.message.edit_caption(
        caption=f"<blockquote><tg-emoji emoji-id=\"{EMOJI['tag']}\">🏷️</tg-emoji> <b>Настройка кастомного тега</b></blockquote>\n\n"
                f"<i>Отправьте новый тег (от {MIN_FAKE_NAME_LENGTH} до {MAX_FAKE_NAME_LENGTH} символов)</i>\n\n"
                f"<b>• Без ссылок и упоминаний\n• Без пробелов</b>",
        reply_markup=get_back_keyboard("settings"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(SettingsState.waiting_for_fakename)
async def set_fakename(message: Message, state: FSMContext):
    name = message.text.strip()
    if not (MIN_FAKE_NAME_LENGTH <= len(name) <= MAX_FAKE_NAME_LENGTH):
        await message.answer(f"❌ Длина от {MIN_FAKE_NAME_LENGTH} до {MAX_FAKE_NAME_LENGTH} символов!")
        return
    if ' ' in name or '@' in name or 'http' in name:
        await message.answer("❌ Недопустимые символы!")
        return
    
    db.update_fake_name(message.from_user.id, name)
    await message.answer(f"✅ Фейк нейм установлен: {name}")
    await state.clear()

@router.callback_query(F.data == "settings_wallet")
async def settings_wallet(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SettingsState.waiting_for_wallet)
    await callback.message.edit_caption(
        caption="<b>💰 Настройка крипто-кошелька</b>\n\n"
                "Отправьте адрес (USDT BEP20/TRC20/TON):",
        reply_markup=get_back_keyboard("settings"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(SettingsState.waiting_for_wallet)
async def set_wallet(message: Message, state: FSMContext):
    wallet = message.text.strip()
    if len(wallet) < 30:
        await message.answer("❌ Неверный формат кошелька!")
        return
    
    db.update_wallet(message.from_user.id, wallet)
    await message.answer(f"✅ Кошелек привязан!\n<code>{wallet}</code>", parse_mode="HTML")
    await state.clear()

@router.callback_query(F.data == "settings_mirror")
async def settings_mirror(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SettingsState.waiting_for_mirror_token)
    await callback.message.edit_caption(
        caption="🪞 <b>Зеркало бота</b>\n\nОтправьте токен бота от @BotFather:",
        reply_markup=get_back_keyboard("settings"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(SettingsState.waiting_for_mirror_token)
async def set_mirror(message: Message, state: FSMContext):
    token = message.text.strip()
    if not token.startswith(('1234567890:AAE', '123456789:AAE')):
        await message.answer("❌ Неверный формат токена!")
        return
    
    db.save_mirror_token(message.from_user.id, token)
    await message.answer("✅ Зеркало создано!")
    await state.clear()

@router.message(Command("logChat"))
async def setup_log_chat(message: Message):
    user = db.get_user(message.from_user.id)
    if not user or user.get('status') != 'approved':
        await message.answer("❌ Нет доступа!")
        return
    
    db.update_log_chat(message.from_user.id, message.chat.id)
    await message.answer(f"✅ Лог-чат установлен!\nID: <code>{message.chat.id}</code>", parse_mode="HTML")
    from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import db
from keyboards import (
    get_community_main_keyboard, get_communities_list_keyboard,
    get_community_actions_keyboard, get_community_create_agree_keyboard,
    get_back_keyboard
)
from config import EMOJI, PHOTOS, MIN_PROFIT_TO_CREATE_COMMUNITY, MAX_COMMISSION_PERCENT

router = Router()

class CommunityCreateState(StatesGroup):
    waiting_for_name = State()
    waiting_for_min_profit = State()
    waiting_for_commission = State()

@router.callback_query(F.data == "community")
async def community_main(callback: CallbackQuery):
    await callback.message.edit_caption(
        caption=f"<tg-emoji emoji-id=\"{EMOJI['community']}\">🌍</tg-emoji> <b>Откройте мир комьюнити</b>",
        reply_markup=get_community_main_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "community_join_list")
async def community_join_list(callback: CallbackQuery):
    communities = db.get_all_communities()
    if not communities:
        await callback.message.edit_caption(
            caption="📭 <b>Пока нет комьюнити</b>",
            reply_markup=get_back_keyboard("community"),
            parse_mode="HTML"
        )
    else:
        await callback.message.edit_caption(
            caption=f"<tg-emoji emoji-id=\"{EMOJI['community']}\">🌍</tg-emoji> <b>Выберите комьюнити:</b>",
            reply_markup=get_communities_list_keyboard(communities),
            parse_mode="HTML"
        )
    await callback.answer()

@router.callback_query(F.data.startswith("community_view_"))
async def community_view(callback: CallbackQuery):
    cid = int(callback.data.split("_")[2])
    community = db.get_community(cid)
    user = db.get_user(callback.from_user.id)
    
    if not community:
        await callback.answer("❌ Комьюнити не найдено!")
        return
    
    can_join = user['total_profit'] >= community['min_profit'] if user else False
    
    text = (
        f"<tg-emoji emoji-id=\"{EMOJI['community_type']}\">🏘️</tg-emoji> <b>Комьюнити «{community['name']}»</b>\n\n"
        f"<i>Тип: {'Приватное' if community['min_profit'] > 0 else 'Публичное'}</i>\n"
        f"<i>Комиссия: {community['commission_percent']}%</i>\n"
        f"<i>Мин. профит: {community['min_profit']:,} RUB</i>\n\n"
        f"<b>📊 Статистика:</b>\n"
        f"<i>Сегодня: +{community['today_profit']:,} RUB</i>\n"
        f"<i>Всего: +{community['total_profits']:,} RUB</i>"
    )
    
    if not can_join and community['min_profit'] > 0:
        text += f"\n\n⚠️ <b>Не хватает {community['min_profit'] - user['total_profit']:,} RUB</b>"
    
    await callback.message.edit_caption(
        caption=text,
        reply_markup=get_community_actions_keyboard(cid),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("community_request_"))
async def community_request(callback: CallbackQuery):
    cid = int(callback.data.split("_")[2])
    user = db.get_user(callback.from_user.id)
    community = db.get_community(cid)
    
    if user['total_profit'] < community['min_profit']:
        await callback.answer("❌ Не хватает профита!", show_alert=True)
        return
    
    db.request_join_community(callback.from_user.id, cid, "Хочу вступить")
    await callback.message.answer("✅ Заявка отправлена!")
    await callback.answer()

@router.callback_query(F.data == "community_create_start")
async def community_create_start(callback: CallbackQuery):
    user = db.get_user(callback.from_user.id)
    if user['total_profit'] < MIN_PROFIT_TO_CREATE_COMMUNITY:
        await callback.answer(f"❌ Нужно {MIN_PROFIT_TO_CREATE_COMMUNITY:,} RUB!", show_alert=True)
        return
    
    rules = (
        "<b>📃 Правила создания комьюнити</b>\n\n"
        "<b>• Реклама запрещена</b> – нельзя продвигать свои каналы\n"
        "<b>• Помогайте участникам</b> – вы обязаны поддерживать воркеров\n"
        "<b>• Честность прежде всего</b> – запрещено обманывать участников\n\n"
        "Нажмите кнопку, если согласны."
    )
    
    await callback.message.edit_caption(
        caption=rules,
        reply_markup=get_community_create_agree_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "community_create_agree")
async def community_create_agree(callback: CallbackQuery, state: FSMContext):
    await state.set_state(CommunityCreateState.waiting_for_name)
    await callback.message.edit_caption(
        caption="📝 <b>Введите название комьюнити:</b>\n\n⚠️ Без запрещённых слов",
        reply_markup=get_back_keyboard("community"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(CommunityCreateState.waiting_for_name)
async def create_community_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if db.get_community_by_name(name):
        await message.answer("❌ Такое название уже существует!")
        return
    
    await state.update_data(name=name)
    await state.set_state(CommunityCreateState.waiting_for_min_profit)
    await message.answer("📝 <b>Введите минимальный профит для вступления:</b>", parse_mode="HTML")

@router.message(CommunityCreateState.waiting_for_min_profit)
async def create_community_min_profit(message: Message, state: FSMContext):
    try:
        min_profit = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите число!")
        return
    
    await state.update_data(min_profit=min_profit)
    await state.set_state(CommunityCreateState.waiting_for_commission)
    await message.answer(f"📝 <b>Введите комиссию (0-{MAX_COMMISSION_PERCENT}%):</b>", parse_mode="HTML")

@router.message(CommunityCreateState.waiting_for_commission)
async def create_community_commission(message: Message, state: FSMContext):
    try:
        commission = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите число!")
        return
    
    if not (0 <= commission <= MAX_COMMISSION_PERCENT):
        await message.answer(f"❌ Комиссия от 0 до {MAX_COMMISSION_PERCENT}%!")
        return
    
    data = await state.get_data()
    db.create_community(message.from_user.id, data['name'], data['min_profit'], commission)
    await message.answer(f"✅ Комьюнити «{data['name']}» создано!")
    await state.clear()

@router.callback_query(F.data == "community_top")
async def community_top(callback: CallbackQuery):
    top = db.get_top_communities(10)
    all_comms = db.get_all_communities()
    total = sum(c['total_profits'] for c in all_comms)
    
    if not top:
        text = "📭 <b>Нет комьюнити</b>"
    else:
        lines = "\n".join([f"<tg-emoji emoji-id=\"{EMOJI['top_emoji']}\">🏆</tg-emoji> <i>{c['name']} - {c['total_profits']:,} RUB</i>" for c in top])
        text = f"<tg-emoji emoji-id=\"{EMOJI['top']}\">🏆</tg-emoji> <b>Лучшие комьюнити:</b>\n\n{lines}\n\n<i>Касса: {total:,} RUB</i>"
    
    await callback.message.edit_caption(
        caption=text,
        reply_markup=get_back_keyboard("community"),
        parse_mode="HTML"
    )
    await callback.answer()
    