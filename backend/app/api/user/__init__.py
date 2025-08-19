from fastapi import APIRouter
from app.api.user.auth import auth_module
from app.api.user.profile import profile_module

user_router = APIRouter()

user_router.include_router(
    auth_module,
    prefix="/auth",
    tags=["auth"],
    responses={404: {"description": "Not found"}},
)

user_router.include_router(
    profile_module,
    prefix="/profile",
    tags=["profile"],
    responses={404: {"description": "Not found"}},
)