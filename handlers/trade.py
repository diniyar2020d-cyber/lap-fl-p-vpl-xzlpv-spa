from aiogram import Router, F
from aiogram.types import CallbackQuery
from keyboards import get_back_keyboard

router = Router()

@router.callback_query(F.data == "trade")
async def trade_section(callback: CallbackQuery):
    await callback.message.edit_caption(
        caption="📊 <b>Трейд раздел</b>\n\n"
                "Торгуйте и зарабатывайте вместе с нами!\n\n"
                "<i>Функционал в разработке...</i>\n\n"
                "Доступно:\n"
                "• Прямые сделки\n"
                "• Торговые сигналы\n"
                "• Аналитика рынка",
        reply_markup=get_back_keyboard("main_menu"),
        parse_mode="HTML"
    )
    await callback.answer()