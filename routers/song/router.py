from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.params import Body, Query
from sqlalchemy.ext.asyncio import AsyncSession

from common_lib.background_tasks import insert_user_requests
from common_lib.logger import logger_router as logger
from database.repo.session import get_session
from database.repo.song_categories import SongCategoryRepo
from database.repo.songs import SongCruds
from routers.common.responses import RESPONSES
from schemas import song as song_schemes
from schemas.responses import Meta, ResponseCreate, ResponseData, ResponseDelete, ResponseUpdate

SONG_CATEGORY_TAG = ["song_category"]
SONG_TAG = ["song"]

song_router = APIRouter(prefix="/songs")


async def get_song_repository(
    session: AsyncSession = Depends(get_session),
) -> SongCruds:
    return SongCruds(session=session)


async def get_song_category_repo(
    session: AsyncSession = Depends(get_session),
) -> SongCategoryRepo:
    return SongCategoryRepo(session=session)


@song_router.post(
    path="/",
    tags=SONG_TAG,
    summary="Добавить песню",
    response_model=ResponseCreate[song_schemes.SongResponse],
    description="Работает/проверено",
    status_code=status.HTTP_201_CREATED,
)
async def insert_song(
    songs: Annotated[list[song_schemes.SongCreate], Body(description="Тело песни")],
    song_repo: SongCruds = Depends(get_song_repository),
):

    for song in songs:
        if await song_repo.get_data(
            row_filter={
                "title": song.title,
                "category": song.category,
            }
        ):
            logger.warning(f"Попытка вставки существующей песни в БД {song}")
            raise HTTPException(
                status_code=400,
                detail=f"Данная песня уже существует в БД. Песня {song.title}",
            )

    data = await song_repo.insert_data(body=[song.model_dump() for song in songs])

    return ResponseCreate(data=data, meta=Meta(total=len(data)))


@song_router.get(
    path="/",
    tags=SONG_TAG,
    response_model=ResponseData[song_schemes.SongResponseWithCategory],
    summary="Получить песни",
    description="Работает/проверено",
    responses=RESPONSES,
)
async def get_songs(
    bg_task: BackgroundTasks,
    song_ids: Annotated[
        list[int] | None,
        Query(
            description="Список id песен",
        ),
    ] = None,
    tg_user_id: Annotated[
        int | None, Query(description="Id пользователя telegram")
    ] = None,
    category_id: Annotated[
        int | None, Query(description="Id категории, песни которой нужно получить")
    ] = None,
    is_create_user_request: Annotated[
        bool, Query(description="Создать записи в таблице запросов пользователей")
    ] = False,
    song_repo: SongCruds = Depends(get_song_repository),
):

    songs = await song_repo.get_songs(
        song_ids=song_ids,
        category_id=category_id,
    )

    if is_create_user_request and tg_user_id:
        bg_task.add_task(func=insert_user_requests, tg_user_id=tg_user_id, data=songs)

    return ResponseData(data=songs, meta=Meta(total=len(songs)))


@song_router.put(
    path="/",
    tags=SONG_TAG,
    summary="Обновить песню",
    description="Работает",
    status_code=status.HTTP_200_OK,
    response_model=ResponseUpdate[song_schemes.SongResponse],
)
async def update_song_by_id(
    song: Annotated[song_schemes.SongResponse, Body(description="Тело песни")],
    song_repo: SongCruds = Depends(get_song_repository),
):
    created_row = await song_repo.get_data_by_ids([song.id])

    if not created_row:
        raise HTTPException(
            status_code=400, detail="Попытка обновления несуществующей записи"
        )

    updated_song = await song_repo.update_data(
        row_id=song.id,
        body=song.model_dump()
    )

    return ResponseUpdate(
        updated_row=updated_song,
    )

@song_router.delete(
    path="/",
    tags=SONG_TAG,
    response_model=ResponseDelete[song_schemes.SongResponse],
    summary="Удалить песню",
    description="Работает/проверено",
    status_code=status.HTTP_200_OK,
)
async def delete_song_by_id(
    song_ids: Annotated[list[int], Query(description="Id песни")],
    song_repo: SongCruds = Depends(get_song_repository),
):

    for song_id in song_ids:
        if not (created_category := await song_repo.get_data(row_ids=[song_id])):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Не найдена песня с указанным id {song_id}"
            )

    deleted_rows = await song_repo.delete_data(row_ids=song_ids)

    return ResponseDelete(deleted_rows=deleted_rows, meta=Meta(total=len(deleted_rows)))


@song_router.get(
    path="/search/",
    tags=SONG_TAG,
    response_model=ResponseData[song_schemes.SongResponse],
    summary="Поиск песен по названию",
    description="Работает/проверено",
)
async def search_songs_by_title(
    title_song: Annotated[
        str, Query(description="Текст, по которому осуществляется поиск")
    ],
    song_repo: SongCruds = Depends(get_song_repository),
):

    songs = await song_repo.search_all_songs_by_title(title_song=title_song)

    return ResponseData(data=songs, meta=Meta(total=len(songs)))


@song_router.get(
    path="/categories/",
    tags=SONG_CATEGORY_TAG,
    response_model=ResponseData[song_schemes.CategorySongResponse],
    summary="Получить категории песен",
    description="Работает/проверено",
)
async def get_categories(
    category_ids: Annotated[list[int] | None, Query(description="Id категорий")] = None,
    is_only_parents: Annotated[
        bool,
        Query(
            description="Вернуть категории у которых нет родителя. В случае true из переданных category_ids вернет только те, у которых нет родителя"
        ),
    ] = False,
    song_category_repo: SongCategoryRepo = Depends(get_song_category_repo),
):
    row_filter = {"parent_id": None} if is_only_parents else {}

    categories = await song_category_repo.get_data(
        row_ids=category_ids, row_filter=row_filter
    )

    return ResponseData(data=categories, meta=Meta(total=len(categories)))


@song_router.get(
    path="/categories/childrens/",
    tags=SONG_CATEGORY_TAG,
    response_model=ResponseData[song_schemes.CategorySongResponse],
    summary="Получить дочерние категории категорий",
)
async def get_childs_categories(
    category_id: Annotated[
        int | None, Query(description="Id категории, детей которой нужно получить")
    ] = None,
    category_repo: SongCategoryRepo = Depends(get_song_category_repo),
):

    categories = await category_repo.get_data(row_filter={"parent_id": category_id})

    return ResponseData(data=categories, meta=Meta(total=len(categories)))


@song_router.post(
    path="/categories/",
    tags=SONG_CATEGORY_TAG,
    summary="Добавить категорию",
    response_model=ResponseCreate[song_schemes.CategorySongResponse],
    description="Работает/проверено",
    status_code=status.HTTP_201_CREATED,
)
async def insert_category(
    categories: Annotated[
        list[song_schemes.CategorySongCreate], Body(description="Тело категории")
    ],
    category_repo: SongCategoryRepo = Depends(get_song_category_repo),
):
    for category in categories:
        if await category_repo.get_data(row_filter={"name": category.name}):
            logger.warning(f"Попытка вставки существующей категории в БД {category}")
            raise HTTPException(
                status_code=500, detail="Данная категория уже существует в БД"
            )

    new_categories = await category_repo.insert_data(
        body=[category.model_dump() for category in categories]
    )

    return ResponseCreate(data=new_categories, meta=Meta(total=len(new_categories)))


@song_router.put(
    path="/categories/",
    tags=SONG_CATEGORY_TAG,
    summary="Обновить категорию",
    status_code=status.HTTP_200_OK,
    response_model=ResponseUpdate[song_schemes.CategorySongResponse],
)
async def update_category(
    category: Annotated[
        song_schemes.CategorySongResponse, Body(description="Тело категории")
    ],
    category_repo: SongCategoryRepo = Depends(get_song_category_repo),
):
    created_row = await category_repo.get_data_by_ids([category.id])

    if not created_row:
        raise HTTPException(
            status_code=400, detail="Попытка обновления несуществующей записи"
        )

    updated_category = await category_repo.update_data(
        body=category.model_dump(),
        row_id=category.id,
    )

    return ResponseUpdate(
        updated_row=updated_category,
    )


@song_router.delete(
    path="/categories/",
    tags=SONG_CATEGORY_TAG,
    summary="Удалить категорию",
    response_model=ResponseDelete[song_schemes.CategorySongResponse],
    description="Работает/проверено",
    status_code=status.HTTP_200_OK,
)
async def delete_category(
    category_ids: Annotated[list[int], Query(description="Id категории")],
    category_repo: SongCategoryRepo = Depends(get_song_category_repo),
):
    for category_id in category_ids:
        if not (created_category := await category_repo.get_data(row_ids=[category_id])):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Не найдена категория с указанным id {category_id}"
            )

    deleted_rows = await category_repo.delete_data(row_ids=category_ids)

    return ResponseDelete(
        deleted_rows=deleted_rows,
        meta=Meta(total=len(deleted_rows)),
    )
