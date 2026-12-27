import urllib.parse
from typing import Annotated

from fastapi import (
    BackgroundTasks,
    File,
    HTTPException,
    UploadFile,
    status, APIRouter,
    Depends
)
from fastapi.params import Body, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import JSONResponse, Response

# from common_lib.background_tasks import insert_user_requests
from common_lib.file_storage.file_manager import file_manager
from database.repo.session import get_session
from database.repo.legends import LegendsRepo
from schemas import pyggy_bank as pb_schemes
from schemas.responses import Meta, ResponseCreate, ResponseData, ResponseUpdate
from schemas.service import AdditionalPath

PIGGY_BANK_LEGEND_TAG = "piggy_bank_legend"

legends_router = APIRouter(
    prefix="/legends",
    tags=[PIGGY_BANK_LEGEND_TAG],
)

async def get_legends_repo(
    session: AsyncSession = Depends(get_session)
) -> LegendsRepo:
    return LegendsRepo(session)


@legends_router.get(
    path="/",
    response_model=ResponseData[pb_schemes.PiggyBankBaseStructureResponse],
    summary="Получить легенды",
)
async def get_legends(
    bg_task: BackgroundTasks,
    legend_ids: Annotated[
        list[int] | None, Query(description="Список id легенд")
    ] = None,
    tg_user_id: Annotated[
        list[int] | None, Query(description="Id пользователя telegram")
    ] = None,
    is_create_user_request: Annotated[
        bool, Query(description="Создать записи в таблице запросов пользователей")
    ] = False,
    legend_repo: LegendsRepo = Depends(get_legends_repo),
):
    legends = await legend_repo.get_data(
        row_ids=legend_ids,
    )

    # if is_create_user_request and tg_user_id:
    #     bg_task.add_task(func=insert_user_requests, tg_user_id=tg_user_id, data=legends)

    return ResponseData(data=legends, meta=Meta(total=len(legends)))


@legends_router.get(
    path="/by_group/",
    response_model=ResponseData[pb_schemes.PiggyBankBaseStructureResponse],
    summary="Получить легенды по группе детей",
)
async def get_legends_by_group(
    group_id: Annotated[int, Query(description="Id группы детей")],
    legend_repo: LegendsRepo = Depends(get_legends_repo),
):
    legends = await legend_repo.get_legends_by_group(group_id=group_id)

    return ResponseData(data=legends, meta=Meta(total=len(legends)))


@legends_router.post(
    path="/",
    response_model=ResponseCreate[pb_schemes.PiggyBankBaseStructureResponse],
    summary="Создать легенду",
)
async def create_legend(
    legends: Annotated[
        list[pb_schemes.PiggyBankBaseStructureCreate], Body(description="Тело легенды")
    ],
    legend_repo: LegendsRepo = Depends(get_legends_repo),
):
    for legend in legends:
        if await legend_repo.get_data(
            row_filter={"title": legend.title}
        ):
            raise HTTPException(
                status_code=500, detail="Данная легенда уже существует в БД"
            )

    if new_legends_data := await legend_repo.insert_legend_transaction(legends=legends):
        return ResponseCreate(
            data=new_legends_data, meta=Meta(total=len(new_legends_data))
        )

    raise HTTPException(status_code=500, detail="Произошла ошибка при создании легенды")

@legends_router.put(
    path="/",
    response_model=ResponseUpdate[pb_schemes.PiggyBankBaseStructureResponse],
    summary="Обновить легенду"
)
async def update_legends(
    legend: Annotated[pb_schemes.PiggyBankBaseStructureResponse, Body(description="Тело КТД")],
    legend_repo: LegendsRepo = Depends(get_legends_repo)
):
    if not (created_legend := await legend_repo.get_data(
        row_ids=[legend.id]
    )):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Не найдена легенда с указанным id"
        )

    updated_row = await legend_repo.update_data(
        row_id=legend.id,
        body=legend.model_dump()
    )

    return ResponseUpdate(
        updated_row=updated_row,
    )

@legends_router.put(
    path="/file/",
    tags=[PIGGY_BANK_LEGEND_TAG],
    summary="Добавить/Обновить файл легенды",
)
async def load_legend_file(
    legend_id: Annotated[int, Query(description="Id легенды")],
    file: Annotated[UploadFile, File(description="Файл для легенды")],
    legend_repo: LegendsRepo = Depends(get_legends_repo),
):
    if not await file_manager.save_file(
        file=file, additional_path=AdditionalPath.LEGENDS_PATH
    ):
        raise HTTPException(
            status_code=500,
            detail="Возникла ошибка при сохранении файла",
        )

    if not await legend_repo.update_data(
        row_id=legend_id,
        body={
            "file_path": f"{AdditionalPath.LEGENDS_PATH.value}/{file.filename}",
        },
    ):
        raise HTTPException(status_code=500, detail={"message": "Ошибка сохранения"})

    return JSONResponse(status_code=201, content={"message": "Запись сохранена"})


@legends_router.get(
    path="/file/", summary="Получить файл легенды"
)
async def get_legend_file(
    legend_id: Annotated[int, Query(description="Id легенды")],
    legend_repo: LegendsRepo = Depends(get_legends_repo),
) -> Response:

    if not (
        legend := await legend_repo.get_data(
            row_ids=[legend_id],
        )
    ):
        raise HTTPException(
            status_code=500, detail=f"Не найдена легенда под id {legend_id}"
        )

    if not (filepath := legend[0].file_path):
        raise HTTPException(
            status_code=404, detail=f"Не найден связанный файл по пути {filepath}"
        )

    file = await file_manager.get_file(filepath)

    headers_data = {
        "file_type": file.suffix,
        "filename": urllib.parse.quote(file.filename.encode("utf-8")),
    }

    return Response(
        content=file.file_data, media_type=file.content_type, headers=headers_data
    )