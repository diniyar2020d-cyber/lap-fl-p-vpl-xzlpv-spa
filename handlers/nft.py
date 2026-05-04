from aiogram import Router, F
from aiogram.types import CallbackQuery
from keyboards import get_back_keyboard

router = Router()

@router.callback_query(F.data == "nft")
async def nft_section(callback: CallbackQuery):
    await callback.message.edit_caption(
        caption="🖼️ <b>НФТ раздел</b>\n\n"
                "Здесь будут отображаться ваши НФТ коллекции.\n\n"
                "<i>Функционал в разработке...</i>\n\n"
                "Вы сможете:\n"
                "• Покупать и продавать НФТ\n"
                "• Участвовать в аукционах\n"
                "• Создавать свои коллекции",
        reply_markup=get_back_keyboard("main_menu"),
        parse_mode="HTML"
    )
    await callback.answer()