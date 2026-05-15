# handlers/__init__.py
from aiogram import Router
from .promo import router as promo_router
from .start import router as start_router
from .mine import router as mine_router
from .drill import router as drill_router
from .factory import router as factory_router
from .sale import router as sale_router
from .top import router as top_router
from .profile import router as profile_router
from .mono import router as mono_router

routers = [
    start_router,
    mono_router,
    mine_router,
    drill_router,
    factory_router,
    sale_router,
    top_router,
    profile_router,
    promo_router,
]
