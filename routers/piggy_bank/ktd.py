import urllib.parse
from typing import Annotated

from fastapi import (
    BackgroundTasks,
    File,
    HTTPException,
    UploadFile,
    APIRouter,
    status
)

from fastapi.params import Body, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import JSONResponse, Response

from common_lib.file_storage.file_manager import file_manager
from database.repo.session import get_session
from schemas import pyggy_bank as pb_schemes
from schemas.responses import Meta, ResponseCreate, ResponseData, ResponseUpdate
from schemas.service import AdditionalPath
from database.repo.ktd import KTDRepo

PIGGY_BANK_KTD_TAG = "piggy_bank_ktd"

ktds_router = APIRouter(
    prefix="/ktd",
    tags=[PIGGY_BANK_KTD_TAG],
)

async def get_ktd_repo(
    session: AsyncSession = Depends(get_session) # noqa: B008
) -> KTDRepo:
    return KTDRepo(session)


@ktds_router.get(
    path="/",
    response_model=ResponseData[pb_schemes.PiggyBankBaseStructureResponse],
    summary="Получить КТД",
)
async def get_ktd_by_id(
    bg_task: BackgroundTasks,
    ktd_ids: Annotated[list[int] | None, Query(description="Список id КТД")] = None,
    tg_user_id: Annotated[
        list[int] | None, Query(description="Id пользователя telegram")
    ] = None,
    is_create_user_request: Annotated[
        bool, Query(description="Создать записи в таблице запросов пользователей")
    ] = False,
    ktd_repo: KTDRepo = Depends(get_ktd_repo)
):

    ktds = await ktd_repo.get_data(row_ids=ktd_ids)

    # if is_create_user_request and tg_user_id:
    #     bg_task.add_task(func=insert_user_requests, tg_user_id=tg_user_id, data=ktds)

    return ResponseData(data=ktds, meta=Meta(total=len(ktds)))


@ktds_router.post(
    path="/",
    response_model=ResponseCreate[pb_schemes.PiggyBankBaseStructureResponse],
    summary="Создать КТД",
)
async def create_ktd(
    ktds: Annotated[
        list[pb_schemes.PiggyBankBaseStructureCreate],
        Body(description="Данные для создания КТД"),
    ],
    ktd_repo: KTDRepo = Depends(get_ktd_repo)
):
    for ktd in ktds:
        if await ktd_repo.get_data(
            row_filter={
                "title": ktd.title,
            },
        ):
            raise HTTPException(
                status_code=400, detail="Данное КТД уже существует в БД"
            )

    if new_ktds_data := await ktd_repo.insert_ktd_transaction(ktds=ktds):
        return ResponseCreate(data=new_ktds_data, meta=Meta(total=len(new_ktds_data)))

    raise HTTPException(status_code=500, detail="Произошла ошибка при создании КТД")


@ktds_router.get(
    path="/by_group/",
    response_model=ResponseData[pb_schemes.PiggyBankBaseStructureResponse],
    summary="Получить КТД по группе детей",
)
async def get_ktd_by_group(
    group_id: Annotated[int, Query(description="Id группы детей")],
    ktd_repo: KTDRepo = Depends(get_ktd_repo)
):
    ktds = await ktd_repo.get_ktd_by_group(group_id=group_id)

    return ResponseData(data=ktds, meta=Meta(total=len(ktds)))


@ktds_router.put(
    path="/file/", summary="Загрузить/Обновить файл КТД"
)
async def load_ktd_file(
    ktd_id: Annotated[int, Query(description="Id КТД")],
    file: Annotated[UploadFile, File(description="Файл для КТД")],
    ktd_repo: KTDRepo = Depends(get_ktd_repo)
):
    if not await file_manager.save_file(
        file=file, additional_path=AdditionalPath.KTD_PATH
    ):
        raise HTTPException(
            status_code=500, detail="Возникла ошибка при сохранении файла"
        )

    if not await ktd_repo.update_data(
        row_id=ktd_id,
        body={
            "file_path": f"{AdditionalPath.KTD_PATH.value}/{file.filename}",
        },
    ):
        raise HTTPException(status_code=500, detail={"message": "Ошибка сохранения"})

    return JSONResponse(status_code=201, content={"message": "Запись сохранена"})


@ktds_router.get(
    path="/file/", summary="Получить файл КТД"
)
async def get_ktd_file(
    ktd_id: Annotated[int, Query(description="Id КТД")],
    ktd_repo: KTDRepo = Depends(get_ktd_repo)
) -> Response:

    if not (
        ktd := await ktd_repo.get_data(model=models.PiggyBankKTD, row_id=ktd_id)
    ):
        raise HTTPException(status_code=404, detail="Не найдено КТД под указанным id")

    if not (filepath := ktd[0].file_path):
        raise HTTPException(
            status_code=404, detail=f"Не найден файл по пути {filepath}"
        )

    file = await file_manager.get_file(filepath)

    headers_data = {
        "file_type": file.suffix,
        "filename": urllib.parse.quote(file.filename.encode("utf-8")),
    }

    return Response(
        content=file.file_data, media_type=file.content_type, headers=headers_data
    )

@ktds_router.put(
    path="/",
    response_model=ResponseUpdate[pb_schemes.PiggyBankBaseStructureResponse],
    summary="Обновить КТД"
)
async def update_ktd(
    ktd: Annotated[pb_schemes.PiggyBankBaseStructureResponse, Body(description="Тело КТД")],
    ktd_repo: KTDRepo = Depends(get_ktd_repo)
):
    if not (created_ktd := await ktd_repo.get_data(
        row_ids=[ktd.id]
    )):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Не найдено КТД с указанным id"
        )

    updated_row = await ktd_repo.update_data(
        row_id=ktd.id,
        body=ktd.model_dump()
    )

    return ResponseUpdate(
        updated_row=updated_row,
    )