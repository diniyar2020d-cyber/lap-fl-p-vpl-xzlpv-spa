from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import EMOJI, FIN_DEPARTMENT_LINK

def get_admin_keyboard(user_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{EMOJI['accept']} Принять", callback_data=f"accept_{user_id}"),
         InlineKeyboardButton(text=f"{EMOJI['reject']} Отклонить", callback_data=f"reject_{user_id}")]
    ])

def get_duo_work_keyboard(user_id: int, from_name: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅", callback_data=f"duo_accept_{user_id}"),
         InlineKeyboardButton(text="❌", callback_data=f"duo_reject_{user_id}")]
    ])

def get_main_menu_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="👤 Профиль", callback_data="profile"), InlineKeyboardButton(text="🖼️ НФТ", callback_data="nft"))
    builder.row(InlineKeyboardButton(text="📊 Трейд", callback_data="trade"), InlineKeyboardButton(text="💎 Эскорт", callback_data="escort"))
    builder.row(InlineKeyboardButton(text="🏦 Прямик", callback_data="pryamik"), InlineKeyboardButton(text="👥 Комьюнити", callback_data="community"))
    builder.row(InlineKeyboardButton(text="📝 Отправить чек", callback_data="send_check"), InlineKeyboardButton(text="⭐ Наставники", callback_data="mentors"))
    builder.row(InlineKeyboardButton(text="ℹ️ О проекте", callback_data="about"), InlineKeyboardButton(text="⚙️ Настройки", callback_data="settings"))
    return builder.as_markup()

def get_profile_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💸 Прямик", callback_data="pryamik"), InlineKeyboardButton(text="👥 Комьюнити", callback_data="community")],
        [InlineKeyboardButton(text="📊 Профиты", callback_data="my_profits"), InlineKeyboardButton(text="⚙️ Настройки", callback_data="settings")],
        [InlineKeyboardButton(text="◀️ В главное меню", callback_data="main_menu")]
    ])

def get_pryamik_currency_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🇷🇺 RUB", callback_data="pryamik_rub"), InlineKeyboardButton(text="🇺🇦 UAH", callback_data="pryamik_uah")],
        [InlineKeyboardButton(text="◀️ В меню", callback_data="profile")]
    ])

def get_pryamik_action_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏦 Фин отдел", url=FIN_DEPARTMENT_LINK)],
        [InlineKeyboardButton(text="◀️ В меню", callback_data="profile")]
    ])

def get_community_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Вступить", callback_data="community_join_list"), InlineKeyboardButton(text="✨ Создать", callback_data="community_create_start")],
        [InlineKeyboardButton(text="🏆 Лучшие комьюнити", callback_data="community_top"), InlineKeyboardButton(text="◀️ В профиль", callback_data="profile")]
    ])

def get_communities_list_keyboard(communities):
    builder = InlineKeyboardBuilder()
    for c in communities[:10]:
        builder.row(InlineKeyboardButton(text=f"🏘️ {c['name']}", callback_data=f"community_view_{c['id']}"))
    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data="community"))
    return builder.as_markup()

def get_community_actions_keyboard(community_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Отправить заявку", callback_data=f"community_request_{community_id}"),
         InlineKeyboardButton(text="◀️ Назад", callback_data="community_join_list")]
    ])

def get_community_create_agree_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Ознакомлен и согласен", callback_data="community_create_agree")],
        [InlineKeyboardButton(text="◀️ К панели комьюнити", callback_data="community")]
    ])

def get_back_keyboard(back_to: str):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="◀️ Назад", callback_data=back_to)]])

def get_settings_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎭 Анонимность", callback_data="settings_anon"), InlineKeyboardButton(text="🏷️ Фейк нейм", callback_data="settings_fakename")],
        [InlineKeyboardButton(text="📝 Описание", callback_data="settings_description"), InlineKeyboardButton(text="📋 Лог-Чат", callback_data="settings_logchat")],
        [InlineKeyboardButton(text="💰 Настройки выплат", callback_data="settings_wallet"), InlineKeyboardButton(text="🤝 Дуо-Ворк", callback_data="settings_duo")],
        [InlineKeyboardButton(text="🪞 Создать зеркало", callback_data="settings_mirror"), InlineKeyboardButton(text="◀️ В профиль", callback_data="profile")]
    ])

def get_anon_keyboard(current_status: bool):
    status_text = "✅ Включена" if current_status else "❌ Выключена"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"Анонимность: {status_text}", callback_data="settings_anon_toggle")],
        [InlineKeyboardButton(text="◀️ К настройкам", callback_data="settings")]
    ])

def get_admin_panel_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💰 Выдать профит", callback_data="admin_give_profit"), InlineKeyboardButton(text="🗑️ Удалить профит", callback_data="admin_delete_profit")],
        [InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_mailing"), InlineKeyboardButton(text="💬 Написать воркеру", callback_data="admin_message_worker")],
        [InlineKeyboardButton(text="📊 Онлайн сегодня", callback_data="admin_online_today"), InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_users_count")],
        [InlineKeyboardButton(text="🔒 Заблокировать", callback_data="admin_block_user"), InlineKeyboardButton(text="💬 Написать в чат", callback_data="admin_chat_send")],
        [InlineKeyboardButton(text="🏠 В главное меню", callback_data="main_menu")]
    ])

def get_services_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🖼️ НФТ", callback_data="service_nft"), InlineKeyboardButton(text="💎 Эскорт", callback_data="service_escort")],
        [InlineKeyboardButton(text="🏦 Прямик", callback_data="service_pryamik"), InlineKeyboardButton(text="📊 Трейдинг", callback_data="service_trade")],
        [InlineKeyboardButton(text="◀️ Отмена", callback_data="admin_cancel")]
    ])

def get_check_services_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🖼️ НФТ", callback_data="check_nft"), InlineKeyboardButton(text="💎 Эскорт", callback_data="check_escort")],
        [InlineKeyboardButton(text="🏦 Прямик", callback_data="check_pryamik"), InlineKeyboardButton(text="📊 Трейдинг", callback_data="check_trade")],
        [InlineKeyboardButton(text="◀️ В меню", callback_data="main_menu")]
    ])

def get_mentors_list_keyboard(mentors: list):
    builder = InlineKeyboardBuilder()
    for m in mentors:
        builder.row(InlineKeyboardButton(text=f"⭐ {m['fake_name'] or m['full_name']} - {m.get('commission', 5)}%", callback_data=f"mentor_select_{m['user_id']}"))
    builder.row(InlineKeyboardButton(text="◀️ В профиль", callback_data="profile"))
    return builder.as_markup()