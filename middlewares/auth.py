from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery, Update
from database import db

class AuthMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        user_id = None
        
        if isinstance(event, Message):
            user_id = event.from_user.id
        elif isinstance(event, CallbackQuery):
            user_id = event.from_user.id
        
        # Проверка на блокировку
        if user_id and db.is_blocked(user_id):
            if isinstance(event, Message):
                await event.answer("❌ Ваш аккаунт заблокирован!\nОбратитесь к администратору.")
            elif isinstance(event, CallbackQuery):
                await event.answer("❌ Ваш аккаунт заблокирован!", show_alert=True)
            return
        
        return await handler(event, data)