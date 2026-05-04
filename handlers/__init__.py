from .start import router as start_router
from .profile import router as profile_router
from .pryamik import router as pryamik_router
from .community import router as community_router
from .settings import router as settings_router
from .admin import router as admin_router
from .about import router as about_router
from .mentors import router as mentors_router
from .check import router as check_router
from .nft import router as nft_router
from .trade import router as trade_router
from .escort import router as escort_router
from .main_menu import router as main_menu_router

routers = [
    start_router,
    profile_router,
    pryamik_router,
    community_router,
    settings_router,
    admin_router,
    about_router,
    mentors_router,
    check_router,
    nft_router,
    trade_router,
    escort_router,
    main_menu_router
]