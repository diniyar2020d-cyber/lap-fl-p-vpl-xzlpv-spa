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
        caption="📝 <b>Выберите направление перевода для отправки чека:</b>\n\nВыберите сервис, по которому хотите отправить чек:",
        reply_markup=get_check_services_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("check_"))
async def send_check_service(callback: CallbackQuery, state: FSMContext):
    service_key = callback.data.split("_")[1]
    service_map = {
        "nft": "🖼️ НФТ",
        "escort": "💎 Эскорт",
        "pryamik": "🏦 Прямик",
        "trade": "📊 Трейдинг"
    }
    
    service = service_map.get(service_key, "Неизвестно")
    await state.update_data(service=service)
    await state.set_state(CheckState.waiting_for_photo)
    
    await callback.message.edit_caption(
        caption=f"📎 <b>Отправьте фото или PDF чека для сервиса {service}:</b>\n\n"
                f"Пожалуйста, убедитесь, что чек чёткий и все данные видны.",
        reply_markup=get_back_keyboard("main_menu"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(CheckState.waiting_for_photo, F.photo | F.document)
async def send_check_photo(message: Message, state: FSMContext):
    data = await state.get_data()
    service = data.get('service', 'Неизвестно')
    
    if message.photo:
        file_id = message.photo[-1].file_id
        file_type = "photo"
    elif message.document:
        file_id = message.document.file_id
        file_type = "document"
    else:
        await message.answer("❌ Пожалуйста, отправьте фото или PDF файл!")
        return
    
    db.save_check_request(message.from_user.id, service, file_id)
    
    # Отправка фин отделу и админам
    fin_text = (
        f"📋 <b>НОВЫЙ ЧЕК НА ПРОВЕРКУ</b>\n\n"
        f"👤 Пользователь: <a href='tg://user?id={message.from_user.id}'>{message.from_user.full_name}</a>\n"
        f"🆔 ID: <code>{message.from_user.id}</code>\n"
        f"💼 Сервис: {service}\n"
        f"📅 Дата: {message.date.strftime('%d.%m.%Y %H:%M')}\n\n"
        f"<i>Для подтверждения выплаты используйте кнопку \"Выдать профит\" в админ-панели</i>"
    )
    
    # Отправляем всем в фин отдел и админам
    for recipient_id in FIN_DEPARTMENT_IDS + ADMIN_IDS:
        try:
            if file_type == "photo":
                await message.bot.send_photo(
                    recipient_id,
                    photo=file_id,
                    caption=fin_text,
                    parse_mode="HTML"
                )
            else:
                await message.bot.send_document(
                    recipient_id,
                    document=file_id,
                    caption=fin_text,
                    parse_mode="HTML"
                )
        except Exception as e:
            print(f"Ошибка отправки фин отделу {recipient_id}: {e}")
    
    await message.answer(
        f"✅ <b>Чек успешно отправлен на проверку!</b>\n\n"
        f"Сервис: {service}\n"
        f"Ожидайте ответа от фин отдела.\n"
        f"Обычно проверка занимает до 24 часов.",
        parse_mode="HTML"
    )
    await state.clear()

@router.message(CheckState.waiting_for_photo)
async def send_check_invalid(message: Message, state: FSMContext):
    await message.answer("❌ Пожалуйста, отправьте фото или PDF файл чека!")