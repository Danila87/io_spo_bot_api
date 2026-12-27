from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from fastapi.params import Body, Query
from sqlalchemy.ext.asyncio import AsyncSession
from common_lib.logger import logger_router as logger
from database.repo.session import get_session
from database.repo.types_game import TypesGameRepo
from schemas import pyggy_bank as pb_schemes
from schemas.responses import Meta, ResponseCreate, ResponseData, ResponseDelete, ResponseUpdate

PIGGY_BANK_TYPE_GAME_TAG = "piggy_bank_type_game"

types_game_router = APIRouter(
    prefix="/types_game",
    tags=[PIGGY_BANK_TYPE_GAME_TAG],
)

async def get_types_game_repo(
    session: AsyncSession = Depends(get_session),  # noqa: B008
) -> TypesGameRepo:
    return TypesGameRepo(session=session)

# Work
@types_game_router.get(
    path="/",
    response_model=ResponseData[pb_schemes.PiggyBankTypeGameResponse],
    summary="Получить типы игр",
)
async def get_types_game(
    type_game_ids: Annotated[
        list[int] | None, Query(description="Список id типов игр")
    ] = None,
    types_game_repo: TypesGameRepo = Depends(get_types_game_repo),  # noqa: B008
):

    types_game = await types_game_repo.get_data(row_ids=type_game_ids)

    return ResponseData(data=types_game, meta=Meta(total=len(types_game)))

# Work
@types_game_router.post(
    path="/",
    summary="Добавить тип игры",
    response_model=ResponseCreate[pb_schemes.PiggyBankTypeGameResponse],
)
async def create_type_game(
    types_game: Annotated[
        list[pb_schemes.PiggyBankTypeGameCreate], Body(description="Тело типа игры")
    ],
    types_game_repo: TypesGameRepo = Depends(get_types_game_repo),  # noqa: B008
):

    for type_game in types_game:
        if await types_game_repo.get_data(row_filter={"title": type_game.title}):
            logger.warning(
                f"Попытка вставки существующего типа игры в БД. Тип игры: {type_game}"
            )
            raise HTTPException(
                status_code=500, detail="Данный тип игры уже существует в БД"
            )

    if new_types_game := await types_game_repo.insert_data(
        body=[type_game.model_dump() for type_game in types_game],
    ):
        return ResponseCreate(data=new_types_game, meta=Meta(total=len(types_game)))


# Work
@types_game_router.put(
    path="/",
    summary="Обновить тип игры",
    response_model=ResponseUpdate[pb_schemes.PiggyBankTypeGameResponse],
)
async def update_type_game(
    type_game: Annotated[pb_schemes.PiggyBankTypeGameResponse, Body(description="Тело типа")],
    type_game_repo: TypesGameRepo = Depends(get_types_game_repo),
):
    existing_type_game = await type_game_repo.get_data(row_ids=[type_game.id])
    if not existing_type_game:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Не найдена запись с указанным id"
        )
    updated_row = await type_game_repo.update_data(
        row_id=type_game.id,
        body=type_game.model_dump()
    )

    return ResponseUpdate(updated_row=updated_row)


# Work
@types_game_router.delete(
    path="/",
    summary="Удалить тип игры",
    response_model=ResponseDelete[pb_schemes.PiggyBankTypeGameResponse],
)
async def delete_type_game(
    type_game_ids: Annotated[list[int], Query(description="Ids удаляемых записей")],
    type_game_repo: TypesGameRepo = Depends(get_types_game_repo),
):
    for type_game_id in type_game_ids:
        if not (created_type_group := await type_game_repo.get_data(row_ids=[type_game_id])):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Не найден тип игры с указанным id {type_game_id}"
            )

    deleted_rows = await type_game_repo.delete_data(row_ids=type_game_ids)

    return ResponseDelete(deleted_rows=deleted_rows)
