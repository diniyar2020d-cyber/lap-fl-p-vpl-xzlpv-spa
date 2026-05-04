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