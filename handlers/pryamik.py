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
    pryamik_text = (
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['pryamik']}\">💸</tg-emoji> <b>Выберите валюту для прямика</b></blockquote>\n\n"
        f"<i>Вы можете получить реквизиты по нужной вам валюте, выбрав ее на клавиатуре</i>"
    )
    
    await callback.message.edit_caption(
        caption=pryamik_text,
        reply_markup=get_pryamik_currency_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("pryamik_"))
async def pryamik_currency(callback: CallbackQuery, state: FSMContext):
    currency = callback.data.split("_")[1]
    region = "🇷🇺 Россия" if currency == "rub" else "🇺🇦 Украина"
    
    await state.update_data(currency=currency, region=region)
    await state.set_state(PryamikState.waiting_for_amount)
    
    # В реальном проекте здесь проверка наличия карты у фин отдела
    has_card = False  # Заглушка
    
    if has_card:
        pryamik_text = (
            f"<blockquote><tg-emoji emoji-id=\"{EMOJI['pryamik']}\">💸</tg-emoji> <b>Прямой перевод</b></blockquote>\n\n"
            f"<b>Регион: {region}</b>\n\n"
            f"<tg-emoji emoji-id=\"{EMOJI['pryamik']}\">💰</tg-emoji> <b>Отправьте сумму в следующем сообщении:</b>\n"
            f"<i>Минимальная сумма: {MIN_PR_YAMIK_AMOUNT} RUB</i>"
        )
        await callback.message.edit_caption(
            caption=pryamik_text,
            reply_markup=get_back_keyboard("pryamik"),
            parse_mode="HTML"
        )
    else:
        pryamik_text = (
            f"<blockquote><tg-emoji emoji-id=\"{EMOJI['pryamik']}\">💸</tg-emoji> <b>Прямой перевод</b></blockquote>\n\n"
            f"<b>Регион: {region}</b>\n\n"
            f"⚠️ <b>На данный момент карты выдаются вручную, нажмите на кнопку \"Фин отдел\"</b>"
        )
        await callback.message.edit_caption(
            caption=pryamik_text,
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
        await message.answer(f"❌ Минимальная сумма для прямика: {MIN_PR_YAMIK_AMOUNT} RUB")
        return
    
    data = await state.get_data()
    currency = data.get('currency', 'rub')
    region = data.get('region', '🇷🇺 Россия')
    
    await message.answer(
        f"✅ Запрос на сумму {amount} RUB в регионе {region} отправлен!\n"
        f"Ожидайте реквизиты от фин отдела."
    )
    
    # Отправка админам/фин отделу
    fin_text = (
        f"<b>💸 ЗАПРОС НА ПРЯМИК</b>\n\n"
        f"👤 Пользователь: <a href='tg://user?id={message.from_user.id}'>{message.from_user.full_name}</a>\n"
        f"🆔 ID: <code>{message.from_user.id}</code>\n"
        f"💰 Сумма: {amount} RUB\n"
        f"🌍 Регион: {region}"
    )
    
    for fin_id in FIN_DEPARTMENT_IDS + ADMIN_IDS:
        try:
            await message.bot.send_message(fin_id, fin_text, parse_mode="HTML")
        except:
            pass
    
    await state.clear()