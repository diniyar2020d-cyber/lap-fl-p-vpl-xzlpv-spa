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
    # Наставники: пользователи с профитом более 10000 RUB
    mentors = [u for u in users if u.get('total_profit', 0) > 10000][:10]
    
    if not mentors:
        await callback.message.edit_caption(
            caption="⭐ <b>Наставники</b>\n\nПока нет доступных наставников.\nЗаработайте более 10,000 RUB чтобы стать наставником!",
            reply_markup=get_back_keyboard("main_menu"),
            parse_mode="HTML"
        )
    else:
        # Добавляем комиссию для отображения (5%)
        for m in mentors:
            m['commission'] = 5
        await callback.message.edit_caption(
            caption="⭐ <b>Выберите наставника:</b>\n\nНаставник будет получать 5% с ваших профитов",
            reply_markup=get_mentors_list_keyboard(mentors),
            parse_mode="HTML"
        )
    await callback.answer()

@router.callback_query(F.data.startswith("mentor_select_"))
async def mentor_select(callback: CallbackQuery, state: FSMContext):
    mentor_id = int(callback.data.split("_")[2])
    mentor = db.get_user(mentor_id)
    user = db.get_user(callback.from_user.id)
    
    if not mentor:
        await callback.answer("❌ Наставник не найден!", show_alert=True)
        return
    
    if user.get('mentor_id'):
        await callback.answer("❌ У вас уже есть наставник!", show_alert=True)
        return
    
    await state.update_data(mentor_id=mentor_id)
    await state.set_state(MentorState.waiting_for_confirm)
    
    await callback.message.edit_caption(
        caption=f"⭐ <b>Наставник: {mentor.get('fake_name') or mentor.get('full_name')}</b>\n\n"
                f"📊 Профит наставника: {mentor['total_profit']:,} RUB\n"
                f"📈 Количество профитов: {mentor['profits_count']}\n"
                f"👥 В команде: {mentor.get('level', 0)} уровень\n\n"
                f"<i>Комиссия наставника: 5% с каждого вашего профита</i>\n\n"
                f"⚠️ <b>Внимание:</b> Вы не сможете сменить наставника после подтверждения!\n\n"
                f"Подтвердите выбор:",
        reply_markup=get_back_keyboard("mentors"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(MentorState.waiting_for_confirm, F.data == "mentors")
async def mentor_cancel(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await mentors_list(callback)

@router.callback_query(MentorState.waiting_for_confirm, F.data.startswith("mentor_confirm_"))
async def mentor_confirm(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    mentor_id = data.get('mentor_id')
    
    if not mentor_id:
        await callback.answer("❌ Ошибка! Попробуйте снова.", show_alert=True)
        await state.clear()
        return
    
    db.update_mentor(callback.from_user.id, mentor_id)
    mentor = db.get_user(mentor_id)
    
    await callback.message.edit_caption(
        caption=f"✅ <b>Вы успешно выбрали наставника!</b>\n\n"
                f"Ваш наставник: {mentor.get('fake_name') or mentor.get('full_name')}\n\n"
                f"Теперь 5% с каждого вашего профита будет автоматически перечисляться наставнику.",
        reply_markup=get_back_keyboard("main_menu"),
        parse_mode="HTML"
    )
    
    # Уведомляем наставника
    try:
        await callback.bot.send_message(
            mentor_id,
            f"⭐ <b>Новый подопечный!</b>\n\n"
            f"Пользователь <a href='tg://user?id={callback.from_user.id}'>{callback.from_user.full_name}</a>\n"
            f"выбрал вас своим наставником!\n\n"
            f"Теперь вы будете получать 5% с его профитов.",
            parse_mode="HTML"
        )
    except:
        pass
    
    await state.clear()
    await callback.answer("✅ Наставник выбран!")

# Добавляем кнопку подтверждения в клавиатуру
def get_mentor_confirm_keyboard(mentor_id: int):
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"mentor_confirm_{mentor_id}")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="mentors")]
    ])

# Переопределяем сообщение с подтверждением
@router.callback_query(MentorState.waiting_for_confirm)
async def mentor_confirm_prompt(callback: CallbackQuery):
    # Эта функция будет вызвана если пользователь нажал на любую другую кнопку
    # Просто игнорируем
    pass