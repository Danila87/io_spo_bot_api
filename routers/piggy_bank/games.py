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

PIGGY_BANK_GAME_TAG = "piggy_bank_game"

games_router = APIRouter(
    prefix="/games",
    tags=[PIGGY_BANK_GAME_TAG]
)

async def get_game_repo(
    session: AsyncSession = Depends(get_session),  # noqa: B008
) -> GameRepo:
    return GameRepo(session=session)


# Work
@games_router.get(
    path="/",
    response_model=ResponseData[pb_schemes.PiggyBankGameResponse],
    summary="Получить игры",
)
async def get_games(
    bg_task: BackgroundTasks,
    game_ids: Annotated[list[int] | None, Query(description="Id игр")] = None,
    tg_user_id: Annotated[
        list[int] | None, Query(description="Id пользователя telegram")
    ] = None,
    is_create_user_request: Annotated[
        bool, Query(description="Создать записи в таблице запросов пользователей")
    ] = False,
    game_repo: GameRepo = Depends(get_game_repo)
):
    games = await game_repo.get_data(row_ids=game_ids)

    # if is_create_user_request and tg_user_id:
    #     bg_task.add_task(func=insert_user_requests, tg_user_id=tg_user_id, data=games)

    return ResponseData(data=games, meta=Meta(total=len(games)))


@games_router.get(
    path="/by_type_group/",
    response_model=ResponseData[pb_schemes.PiggyBankGameResponse],
    summary="Получить игры по типу игры и группе детей",
)
async def get_games_by_type_group(
    type_id: Annotated[int, Query(description="Id типа игры")],
    group_id: Annotated[int, Query(description="Id группы детей")],
    game_repo: GameRepo = Depends(get_game_repo)
):
    games = await game_repo.get_game_by_group_type(group_id=group_id, type_id=type_id)
    return ResponseData(data=games, meta=Meta(total=len(games)))


# Work
@games_router.post(
    path="/",
    response_model=ResponseCreate[pb_schemes.PiggyBankGameResponse],
    summary="Добавить игру",
)
async def insert_game(
    games: Annotated[
        list[pb_schemes.PiggyBankGameCreate], Body(description="Тело игры")
    ],
    game_repo: GameRepo = Depends(get_game_repo)
):
    for game in games:
        intersection_group_type_ids = await game_repo.check_available_game(
            title=game.title, type_ids=game.type_id, group_ids=game.group_id
        )

        if (
            intersection_group_type_ids.group_ids
            and intersection_group_type_ids.type_ids
        ):
            logger.warning(
                f"Попытка вставки существующей игры в БД. Название игры: {game.title}"
            )
            raise HTTPException(
                status_code=400,
                detail="Игра с таким названием уже существует в БД и имеет те же типы и группы, что были переданы.",
            )

    if created_games := await game_repo.insert_game_transaction(games=games):
        return ResponseCreate(data=created_games, meta=Meta(total=len(games)))

    raise HTTPException(status_code=500, detail="Произошла ошибка при создании")

@games_router.put(
    path="/file/",
    summary="Добавить/Обновить файл к игре",
)
async def load_game_file(
    game_id: Annotated[int, Query(description="Id игры")],
    file: Annotated[UploadFile, File(description="Файл для игры")],
    game_repo: GameRepo = Depends(get_game_repo),
):
    if not await file_manager.save_file(
        file=file, additional_path=AdditionalPath.GAMES_PATH
    ):
        logger.error(f"Возникла ошибка при сохранении файла игры. Файл {file.filename}")
        raise HTTPException(
            status_code=500, detail="Возникла ошибка при сохранении файла"
        )

    if not await game_repo.update_data(
        row_id=game_id,
        body={
            "file_path": f"{AdditionalPath.GAMES_PATH.value}/{file.filename}",
        },
    ):
        logger.error(f"Возникла ошибка при обновлении файла игры. Файл {file.filename}")
        raise HTTPException(status_code=500, detail={"message": "Ошибка сохранения"})

    return JSONResponse(status_code=201, content={"message": "Запись сохранена"})


@games_router.get(
    path="/file/",
    summary="Получить файл игры"
)
async def get_game_file(
    game_id: Annotated[int, Query(description="Id игры")],
    game_repo: GameRepo = Depends(get_game_repo),
) -> Response:

    if not (
        game := await game_repo.get_data(
            row_ids=[game_id]
        )
    ):
        raise HTTPException(status_code=404, detail="Игра под указанным id не найдена")

    if not (filepath := game[0].file_path):
        raise HTTPException(
            status_code=404,
            detail=f"Не найден связанный файл по пути {game[0].file_path}",
        )

    file = await file_manager.get_file(filepath)

    headers_data = {
        "file_type": file.suffix,
        "filename": urllib.parse.quote(file.filename.encode("utf-8")),
    }

    return Response(
        content=file.file_data, media_type=file.content_type, headers=headers_data
    )
