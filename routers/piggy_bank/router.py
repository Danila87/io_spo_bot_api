import urllib.parse
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from fastapi.params import Body, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import JSONResponse, Response

# from common_lib.background_tasks import insert_user_requests
from common_lib.file_storage.file_manager import file_manager
from common_lib.logger import logger_router as logger
from database.repo.games import GameRepo
from database.repo.session import get_session
from schemas import pyggy_bank as pb_schemes
from schemas.responses import Meta, ResponseCreate, ResponseData
from schemas.service import AdditionalPath
from .groups import groups_router
from .types_game import types_game_router
from .games import games_router
from .ktd import ktds_router
from .legends import legends_router

piggy_bank_router = APIRouter(prefix="/piggy_bank")

piggy_bank_router.include_router(
    groups_router
)

piggy_bank_router.include_router(
    types_game_router
)

piggy_bank_router.include_router(
    games_router
)

piggy_bank_router.include_router(
    ktds_router
)

piggy_bank_router.include_router(
    legends_router
)