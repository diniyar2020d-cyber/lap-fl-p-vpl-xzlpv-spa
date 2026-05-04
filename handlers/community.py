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
    community_text = (
        f"<tg-emoji emoji-id=\"{EMOJI['community']}\">🌍</tg-emoji> <b>Откройте мир комьюнити</b>\n\n"
        f"Здесь вы можете вступить в существующие комьюнити или создать своё собственное!"
    )
    
    await callback.message.edit_caption(
        caption=community_text,
        reply_markup=get_community_main_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "community_join_list")
async def community_join_list(callback: CallbackQuery):
    communities = db.get_all_communities()
    
    if not communities:
        text = "📭 <b>Пока нет ни одного комьюнити. Будьте первым!</b>"
        await callback.message.edit_caption(
            caption=text,
            reply_markup=get_back_keyboard("community"),
            parse_mode="HTML"
        )
    else:
        text = (
            f"<tg-emoji emoji-id=\"{EMOJI['community']}\">🌍</tg-emoji> <b>Выберите комьюнити в списке ниже</b>"
        )
        await callback.message.edit_caption(
            caption=text,
            reply_markup=get_communities_list_keyboard(communities),
            parse_mode="HTML"
        )
    await callback.answer()

@router.callback_query(F.data.startswith("community_view_"))
async def community_view(callback: CallbackQuery):
    community_id = int(callback.data.split("_")[2])
    community = db.get_community(community_id)
    
    if not community:
        await callback.answer("❌ Комьюнити не найдено!")
        return
    
    # Проверяем, может ли пользователь вступить
    user = db.get_user(callback.from_user.id)
    can_join = user['total_profit'] >= community['min_profit'] if user else False
    
    community_type = "Приватное" if community['min_profit'] > 0 else "Публичное"
    
    view_text = (
        f"<tg-emoji emoji-id=\"{EMOJI['community_type']}\">🏘️</tg-emoji> <b>Комьюнити «{community['name']}»</b>\n\n"
        f"<i>Тип комьюнити:  {community_type}</i>\n"
        f"<i>Процент комьюнити:  {community['commission_percent']}% с каждого профита</i>\n\n"
        f"<i>Минимальный профит для участия:  {community['min_profit']:,} RUB</i>\n\n"
        f"<blockquote><tg-emoji emoji-id=\"{EMOJI['community_stats']}\">📊</tg-emoji> <b>Статистика комьюнити</b></blockquote>\n\n"
        f"<i>Сегодня:  +{community['today_profit']:,} RUB</i>\n"
        f"<i>За неделю:  +{community['week_profit']:,} RUB</i>\n"
        f"<i>Всего:  +{community['total_profits']:,} RUB</i>"
    )
    
    if not can_join and community['min_profit'] > 0:
        view_text += f"\n\n⚠️ <b>Вам не хватает {community['min_profit'] - user['total_profit']:,} RUB для вступления!</b>"
    
    await callback.message.edit_caption(
        caption=view_text,
        reply_markup=get_community_actions_keyboard(community_id),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("community_request_"))
async def community_request(callback: CallbackQuery):
    community_id = int(callback.data.split("_")[2])
    user = db.get_user(callback.from_user.id)
    community = db.get_community(community_id)
    
    if user['total_profit'] < community['min_profit']:
        await callback.answer(f"❌ Вам не хватает {community['min_profit'] - user['total_profit']:,} RUB для вступления!", show_alert=True)
        return
    
    # Создаём заявку
    db.request_join_community(callback.from_user.id, community_id, "Хочу вступить")
    
    # Уведомляем создателя комьюнити
    creator_text = (
        f"📝 <b>Новая заявка в комьюнити «{community['name']}»</b>\n\n"
        f"👤 Пользователь: <a href='tg://user?id={callback.from_user.id}'>{callback.from_user.full_name}</a>\n"
        f"💰 Профит пользователя: {user['total_profit']:,} RUB"
    )
    
    await callback.bot.send_message(community['creator_id'], creator_text, parse_mode="HTML")
    
    await callback.message.answer("✅ Заявка отправлена! Ожидайте решения создателя комьюнити.")
    await callback.answer()

@router.callback_query(F.data == "community_create_start")
async def community_create_start(callback: CallbackQuery):
    # Проверяем условие: сумма профитов > 500.000
    user = db.get_user(callback.from_user.id)
    
    if user['total_profit'] < MIN_PROFIT_TO_CREATE_COMMUNITY:
        await callback.answer(
            f"❌ Для создания комьюнити нужно иметь профит от {MIN_PROFIT_TO_CREATE_COMMUNITY:,} RUB!\n"
            f"Ваш профит: {user['total_profit']:,} RUB",
            show_alert=True
        )
        return
    
    rules_text = (
        f"<b>📃 Правила создания комьюнити</b>\n\n"
        f"<b>• Реклама запрещена</b> – нельзя продвигать свои каналы, боты или сторонние сервисы. Однако продажа услуг и платного входа в комьюнити разрешена.\n\n"
        f"<b>• Помогайте участникам</b> – как создатель, вы обязаны поддерживать и оказывать помощь в ворке.\n\n"
        f"<b>• Честность прежде всего</b> – запрещено вводить в заблуждение, обманывать участников или потенциальных членов комьюнити.\n\n"
        f"<i>Нажмите кнопку ниже, если согласны с правилами.</i>"
    )
    
    await callback.message.edit_caption(
        caption=rules_text,
        reply_markup=get_community_create_agree_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "community_create_agree")
async def community_create_agree(callback: CallbackQuery, state: FSMContext):
    await state.set_state(CommunityCreateState.waiting_for_name)
    
    name_text = (
        f"📝 <b>Введите название вашего комьюнити:</b>\n\n"
        f"⚠️ <b>Важно: Название не должно содержать запрещённые или нецензурные выражения.</b>"
    )
    
    await callback.message.edit_caption(
        caption=name_text,
        reply_markup=get_back_keyboard("community"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(CommunityCreateState.waiting_for_name)
async def community_create_name(message: Message, state: FSMContext):
    name = message.text.strip()
    
    # Простая проверка на запрещённые слова
    forbidden = ['мат', 'хуй', 'пизда', 'бля', 'сука', 'ебать']
    for word in forbidden:
        if word in name.lower():
            await message.answer("❌ Название содержит запрещённые слова!")
            return
    
    # Проверка на уникальность
    if db.get_community_by_name(name):
        await message.answer("❌ Комьюнити с таким названием уже существует!")
        return
    
    await state.update_data(name=name)
    await state.set_state(CommunityCreateState.waiting_for_min_profit)
    
    await message.answer(
        f"📝 <b>Введите минимальное количество профитов для вашего комьюнити:</b>\n\n"
        f"⚠️ <b>Важно: Воркер не сможет вступить в ваше комьюнити, если его общий профит будет меньше указанного значения.</b>",
        parse_mode="HTML"
    )

@router.message(CommunityCreateState.waiting_for_min_profit)
async def community_create_min_profit(message: Message, state: FSMContext):
    try:
        min_profit = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите число!")
        return
    
    if min_profit < 0:
        await message.answer("❌ Минимальный профит не может быть отрицательным!")
        return
    
    await state.update_data(min_profit=min_profit)
    await state.set_state(CommunityCreateState.waiting_for_commission)
    
    await message.answer(
        f"📝 <b>Введите процент, который хотите получать с каждого профита участников вашего комьюнити:</b>\n\n"
        f"⚠️ <b>Важно: Максимально допустимый процент – {MAX_COMMISSION_PERCENT}%.</b>",
        parse_mode="HTML"
    )

@router.message(CommunityCreateState.waiting_for_commission)
async def community_create_commission(message: Message, state: FSMContext):
    try:
        commission = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите число!")
        return
    
    if commission < 0 or commission > MAX_COMMISSION_PERCENT:
        await message.answer(f"❌ Процент должен быть от 0 до {MAX_COMMISSION_PERCENT}%!")
        return
    
    data = await state.get_data()
    
    community_id = db.create_community(
        message.from_user.id,
        data['name'],
        data['min_profit'],
        commission
    )
    
    await message.answer(
        f"✅ <b>Комьюнити «{data['name']}» успешно создано!</b>\n\n"
        f"📊 Минимальный профит: {data['min_profit']:,} RUB\n"
        f"💰 Ваш процент: {commission}%\n"
        f"🆔 ID комьюнити: {community_id}",
        parse_mode="HTML"
    )
    await state.clear()

@router.callback_query(F.data == "community_top")
async def community_top(callback: CallbackQuery):
    top_communities = db.get_top_communities(10)
    all_communities = db.get_all_communities()
    total_all_profits = sum(c['total_profits'] for c in all_communities)
    
    if not top_communities:
        text = "📭 <b>Пока нет комьюнити для отображения</b>"
    else:
        top_list = "\n".join([
            f"<tg-emoji emoji-id=\"{EMOJI['top_emoji']}\">🏆</tg-emoji> <i>{c['name']} - {c['total_profits']:,} RUB</i>"
            for c in top_communities
        ])
        
        text = (
            f"<tg-emoji emoji-id=\"{EMOJI['top']}\">🏆</tg-emoji> <b>Лучшие комьюнити за все время:</b>\n\n"
            f"{top_list}\n\n"
            f"<i>Касса за период: {total_all_profits:,} RUB</i>"
        )
    
    await callback.message.edit_caption(
        caption=text,
        reply_markup=get_back_keyboard("community"),
        parse_mode="HTML"
    )
    await callback.answer()