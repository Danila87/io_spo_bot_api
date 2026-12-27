from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession
from database.repo.session import get_session
from fastapi.params import Body, Query
from common_lib.logger import logger_router as logger
from database.repo.groups import GroupsRepo
from schemas import pyggy_bank as pb_schemes
from schemas.responses import Meta, ResponseCreate, ResponseData, ResponseDelete, ResponseUpdate

PIGGY_BANK_GROUP_TAG = "piggy_bank_group"

groups_router = APIRouter(
    prefix="/groups",
    tags=[PIGGY_BANK_GROUP_TAG],
)


async def get_groups_repo(
    session: AsyncSession = Depends(get_session),  # noqa: B008
) -> GroupsRepo:
    return GroupsRepo(session=session)

# Work
@groups_router.get(
    path="/",
    response_model=ResponseData[pb_schemes.PiggyBankGroupResponse],
    summary="Получить группы детей",
)
async def get_groups(
    group_ids: Annotated[list[int] | None, Query(description="Список id групп")] = None,
    group_repo: GroupsRepo = Depends(get_groups_repo),  # noqa: B008
):

    groups = await group_repo.get_data(row_ids=group_ids)

    return ResponseData(data=groups, meta=Meta(total=len(groups)))

# Work
@groups_router.post(
    path="/",
    summary="Добавить группу детей",
    response_model=ResponseCreate[pb_schemes.PiggyBankGroupResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_group(
    groups: Annotated[
        list[pb_schemes.PiggyBankGroupCreate], Body(description="Тело группы")
    ],
    group_repo: GroupsRepo = Depends(get_groups_repo),  # noqa: B008
):
    for group in groups:
        if await group_repo.get_data(row_filter={"title": group.title}):
            logger.warning(f"Попытка вставки существующей группы в БД. Группа: {group}")
            raise HTTPException(status_code=400, detail="Данная группа уже есть в БД")

    created_groups = await group_repo.insert_data(
        body=[group.model_dump() for group in groups]
    )

    return ResponseCreate(data=created_groups, meta=Meta(total=len(created_groups)))

# Work
@groups_router.delete(
    path="/",
    summary="Удалить группу детей",
    response_model=ResponseDelete[pb_schemes.PiggyBankGroupResponse],
    status_code=status.HTTP_200_OK
)
async def delete_group(
    group_ids: Annotated[list[int], Query(description="ids удаляемых групп")],
    group_repo: GroupsRepo = Depends(get_groups_repo),
):
    for group_id in group_ids:
        if not (created_group := await group_repo.get_data(row_ids=[group_id])):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Не найдена группа с указанным id {group_id}"
            )

    deleted_rows = await group_repo.delete_data(row_ids=group_ids)

    return ResponseDelete(deleted_rows=deleted_rows, meta=Meta(total=len(deleted_rows)))

# Work
@groups_router.put(
    path="/",
    summary="Обновить группу детей",
    response_model=ResponseUpdate[pb_schemes.PiggyBankGroupResponse],
)
async def update_group(
    group: Annotated[pb_schemes.PiggyBankGroupResponse, Body(description="Тело группы")],
    group_repo: GroupsRepo = Depends(get_groups_repo),
):
    existing_group = await group_repo.get_data(row_ids=[group.id])
    if not existing_group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Не найдена группа по указанному id"
        )
    updated_group = await group_repo.update_data(
        row_id=group.id,
        body=group.model_dump()
    )

    return ResponseUpdate(
        updated_row=updated_group
    )