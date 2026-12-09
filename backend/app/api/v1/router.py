from fastapi import APIRouter

from app.api.v1 import auth, avatar, content, me, payments

router = APIRouter(prefix="/api/v1")
router.include_router(auth.router)
router.include_router(me.router)
router.include_router(avatar.router)
router.include_router(content.router)
router.include_router(payments.router)
