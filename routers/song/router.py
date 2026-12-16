from typing import Annotated, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, Depends
from fastapi.params import Body, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common_lib.background_tasks import insert_user_requests
from app.common_lib.logger import logger_router as logger
from app.database import models

from app.database.repo.song_categories import SongCategoryRepo
from app.database.repo.song_cruds import SongCruds

from app.schemas import song as song_schemes
from app.schemas.responses import (Meta, ResponseCreate, ResponseData,
                                   ResponseDelete)

from app.database.repo.session import get_session

SONG_CATEGORY_TAG = 'song_category'
SONG_TAG = 'song'

song_router = APIRouter(prefix='/songs', tags=['song_methods'])

async def get_song_repository(
    session: AsyncSession = Depends(get_session)
) -> SongCruds:
    return SongCruds(session=session)

async def get_song_category_repo(
        session: AsyncSession = Depends(get_session),
) -> SongCategoryRepo:
    return SongCategoryRepo(session=session)

@song_router.post(
    path='/test',
    tags=['song'],
    summary='Добавить песню',
    response_model=ResponseData[song_schemes.SongResponse]
)
async def insert_song(
    songs: Annotated[
        List[song_schemes.SongCreate],
        Body(
            description="Тело песни"
        )
    ],
    song_repo: SongCruds = Depends(get_song_repository),
):

    songs = await song_repo.delete_data(
        row_ids=[45]
    )

    return ResponseCreate(
            data=songs
        )

@song_router.post(
    path='/',
    tags=['song'],
    summary='Добавить песню',
    response_model=ResponseCreate[song_schemes.SongResponse],
    description="Работает/проверено"
)
async def insert_song(
    songs: Annotated[
        List[song_schemes.SongCreate],
        Body(
            description="Тело песни"
        )
    ],
    song_repo: SongCruds = Depends(get_song_repository)
):

    for song in songs:
        if await song_repo.get_data(
            row_filter={
                'title': song.title,
                'category': song.category,
            }
        ):
            logger.warning(f'Попытка вставки существующей песни в БД {song}')
            raise HTTPException(
                status_code=500,
                detail=f'Данная песня уже существует в БД. Песня {song.title}'
            )

    data = await song_repo.insert_data(
            body=[song.model_dump() for song in songs]
    )

    return ResponseCreate(
        data=data,
        meta=Meta(total=len(data))
    )


@song_router.get(
    path='/',
    tags=[SONG_TAG],
    response_model=ResponseData[song_schemes.SongResponseWithCategory],
    summary='Получить песни',
    description="Работает/проверено"
)
async def get_songs(
    bg_task: BackgroundTasks,
    song_ids: Annotated[
        List[int],
        Query(
            description="Список id песен",
        )
    ] = None,
    tg_user_id: Annotated[
        Optional[int],
        Query(
            description="Id пользователя telegram"
        )
    ] = None,
    category_id: Annotated[
        Optional[int],
        Query(
            description="Id категории, песни которой нужно получить"
        )
    ] = None,
    is_create_user_request: Annotated[
        bool,
        Query(
            description="Создать записи в таблице запросов пользователей"
        )
    ] = False,
    song_repo: SongCruds = Depends(get_song_repository)
):

    songs = await song_repo.get_songs(
        song_ids=song_ids,
        category_id=category_id,
    )

    if is_create_user_request and tg_user_id:
        bg_task.add_task(
            func=insert_user_requests,
            tg_user_id=tg_user_id,
            data=songs
        )

    return ResponseData(
        data=songs,
        meta=Meta(total=len(songs))
    )

@song_router.get(
    path='/search/',
    tags=[SONG_TAG],
    response_model=ResponseData[song_schemes.SongResponse],
    summary='Поиск песен по названию',
    description="Работает/проверено"
)
async def search_songs_by_title(
    title_song: Annotated[
        str,
        Query(
            description="Текст, по которому осуществляется поиск"
        )
    ],
):

    songs = await SongCruds.search_all_songs_by_title(
        title_song=title_song
    )

    return ResponseData(
        data=songs,
        meta=Meta(total=len(songs))
    )


@song_router.put(
    path='/',
    tags=[SONG_TAG],
    summary='Обновить песню'
)
async def update_song_by_id(
    song_id: Annotated[
        int,
        Query(
            description="Id песни"
        )
    ],
    song: Annotated[
        song_schemes.SongCreate,
        Body(
            description="Тело песни"
        )
    ],
    song_repo: SongCruds = Depends(get_song_repository)
):

    return await CRUDManagerSQL.update_data(
        model=models.Songs,
        row_id=song_id,
        body=dict(song)
    )


@song_router.delete(
    path='/',
    tags=[SONG_TAG],
    response_model=ResponseDelete[song_schemes.SongResponse],
    summary='Удалить песню',
    description="Работает/проверено"
)
async def delete_song_by_id(
    song_ids: Annotated[
        List[int],
        Query(
            description="Id песни"
        )
    ],
    song_repo: SongCruds = Depends(get_song_repository)
):

    deleted_rows = await song_repo.delete_data(
        row_ids=song_ids
    )

    return ResponseDelete(
        deleted_rows=deleted_rows,
        meta=Meta(total=len(deleted_rows))
    )


@song_router.get(
    path='/categories/',
    tags=[SONG_CATEGORY_TAG],
    response_model=ResponseData[song_schemes.CategorySongResponse],
    summary='Получить категории песен',
    description="Работает/проверено"
)
async def get_categories(
    category_ids: Annotated[
        List[int],
        Query(
            description="Id категорий"
        )
    ] = None,
    is_only_parents: Annotated[
        bool,
        Query(
            description="Вернуть категории у которых нет родителя. В случае true из переданных category_ids вернет только те, у которых нет родителя"
        )
    ] = False,
    song_category_repo: SongCategoryRepo = Depends(get_song_category_repo)
):
    row_filter = {"parent_id": None} if is_only_parents else {}

    categories = await song_category_repo.get_data(
        row_ids=category_ids,
        row_filter=row_filter
    )

    return ResponseData(
        data=categories,
        meta=Meta(total=len(categories))
    )

@song_router.get(
    path='/categories/childrens/',
    tags=[SONG_CATEGORY_TAG],
    response_model=ResponseData[song_schemes.CategorySongResponse],
    summary='Получить дочерние категории категорий'
)
async def get_childs_categories(
    category_id: Annotated[
        int,
        Query(
            description="Id категории, детей которой нужно получить"
        )
    ] = None,
    category_repo: SongCategoryRepo = Depends(get_song_category_repo)
):

    categories = await category_repo.get_data(
        row_filter={
            'parent_id': category_id
        }
    )

    return ResponseData(
        data=categories,
        meta=Meta(total=len(categories))
    )


@song_router.post(
    path='/categories/',
    tags=[SONG_CATEGORY_TAG],
    summary='Добавить категорию',
    response_model=ResponseCreate[song_schemes.CategorySongResponse],
    description="Работает/проверено"
)
async def insert_category(
    categories: Annotated[
        List[song_schemes.CategorySongCreate],
        Body(
            description="Тело категории"
        )
    ],
    category_repo: SongCategoryRepo = Depends(get_song_category_repo)
):
    for category in categories:
        if await category_repo.get_data(
            row_filter={
                'name': category.name
            }
        ):
            logger.warning(f'Попытка вставки существующей категории в БД {category}')
            raise HTTPException(
                status_code=500,
                detail='Данная категория уже существует в БД'
            )

    new_categories = await category_repo.insert_data(
            body=[category.model_dump() for category in categories]
    )

    return ResponseCreate(
        data=new_categories,
        meta=Meta(total=len(new_categories))
    )


@song_router.put(
    path='/categories/',
    tags=[SONG_CATEGORY_TAG],
    summary='Обновить категорию'
)
async def update_category(
    category_id: Annotated[int, Query(
        description="Id категории"
    )],
    category: Annotated[song_schemes.CategorySongCreate, Body(
        description="Тело категории"
    )]
):
    # TODO добавить схему
    pass


@song_router.delete(
    path='/categories/',
    tags=[SONG_CATEGORY_TAG],
    summary='Удалить категорию',
    response_model=ResponseDelete
)
async def delete_category(
    category_ids: Annotated[
        List[int],
        Query(
            description="Id категории"
        )
    ],
    category_repo: SongCategoryRepo = Depends(get_song_category_repo)
):

    deleted_rows = await category_repo.delete_data(
            row_ids=category_ids
    )

    return ResponseDelete(
        deleted_rows=deleted_rows,
        meta=Meta(total=len(deleted_rows)),
    )

