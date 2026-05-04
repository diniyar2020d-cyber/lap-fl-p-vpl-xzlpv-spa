from aiogram import Router, F
from aiogram.types import CallbackQuery
from keyboards import get_back_keyboard

router = Router()

@router.callback_query(F.data == "escort")
async def escort_section(callback: CallbackQuery):
    await callback.message.edit_caption(
        caption="💎 <b>Эскорт раздел</b>\n\n"
                "Элитные услуги и сопровождение.\n\n"
                "<i>Функционал в разработке...</i>\n\n"
                "Доступно:\n"
                "• VIP сопровождение\n"
                "• Мероприятия и вечеринки\n"
                "• Индивидуальный подбор",
        reply_markup=get_back_keyboard("main_menu"),
        parse_mode="HTML"
    )
    await callback.answer()