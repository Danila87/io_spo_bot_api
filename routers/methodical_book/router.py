import urllib.parse
from typing import Annotated, List, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile, Depends, status
from fastapi.params import Body, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import JSONResponse, Response

from common_lib.file_storage.file_manager import file_manager
from common_lib.logger import logger_router as logger
from database import models
from database.repo.methodical_book import MethodicalBookRepo
from database.repo.session import get_session
from schemas import methodical_book as mb_schemes
from schemas.responses import Meta, ResponseCreate, ResponseData, ResponseUpdate, ResponseDelete
from schemas.service import AdditionalPath

methodical_book_router = APIRouter(prefix='/methodical_book', tags=['methodical_book'])


async def get_methodical_repo(
    session: AsyncSession = Depends(get_session)
) -> MethodicalBookRepo:
    return MethodicalBookRepo(session)


@methodical_book_router.get(
    path='/',
    response_model=ResponseData[mb_schemes.MethodicalChaptersResponse],
    summary='Получить главы книги'
)
async def get_chapter(
    chapter_ids: Annotated[List[int], Query(
        description="Список id категорий"
    )] = None,
    is_only_parents: Annotated[bool, Query(
        description="Вернуть главы у которых нет родителя."
    )] = False,
    methodical_repo: MethodicalBookRepo = Depends(get_methodical_repo)
):
    row_filter = {"parent_id": None} if is_only_parents else {}

    chapters = await methodical_repo.get_data(
        row_ids=chapter_ids,
        row_filter=row_filter
    )

    return ResponseData(
        data=chapters,
        meta=Meta(total=len(chapters))
    )


@methodical_book_router.post(
    path='/',
    summary='Добавить главу',
    response_model=ResponseCreate[mb_schemes.MethodicalChaptersResponse]
)
async def create_chapter_methodical_book(
    chapters: Annotated[List[mb_schemes.MethodicalChapterCreate], Body(
        description="Тело главы",
    )],
    methodical_repo: MethodicalBookRepo = Depends(get_methodical_repo)
):

    for chapter in chapters:
        if await methodical_repo.get_data(
            row_filter={
                'title': chapter.title,
                'parent_id': chapter.parent_id
            }
        ):
            logger.warning(f'Попытка вставки существующей главы в БД. Глава: {chapter}')
            raise HTTPException(
                status_code=400,
                detail='Данная глава уже существует в БД'
            )

    new_chapters = await methodical_repo.insert_data(
        body=[chapter.model_dump() for chapter in chapters]
    )

    return ResponseCreate(
        data=new_chapters,
        meta=Meta(total=len(new_chapters))
    )


@methodical_book_router.put(
    path='/',
    response_model=ResponseUpdate[mb_schemes.MethodicalChaptersResponse],
    summary='Обновить главу книги'
)
async def update_chapter(
    methodical_data: Annotated[mb_schemes.MethodicalChaptersUpdate, Body(description="Тело главы")],
    methodical_repo: MethodicalBookRepo = Depends(get_methodical_repo)
):
    if not (created_chapter := await methodical_repo.get_data(
        row_ids=[methodical_data.id]
    )):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Не найдена глава с указанным id"
        )

    updated_chapter = await methodical_repo.update_data(
        row_id=methodical_data.id,
        body=methodical_data.model_dump(),
    )

    return ResponseUpdate(
        updated_row=updated_chapter,
    )


@methodical_book_router.delete(
    path="/",
    summary="Удалить главу",
    response_model=ResponseDelete[mb_schemes.MethodicalChaptersResponse]
)
async def delete_chapter(
    chapter_ids: Annotated[List[int], Query(description="Список ids глав")],
    methodical_repo: MethodicalBookRepo = Depends(get_methodical_repo)
):
    for id_chapter in chapter_ids:
        if not (created_chapter := await methodical_repo.get_data_by_ids(
            row_ids=[id_chapter]
        )
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Не найдена глава по указанному id {id_chapter}"
            )

    result = await methodical_repo.delete_data(
        row_ids=chapter_ids
    )

    return ResponseDelete(
       deleted_rows=result,
    )


@methodical_book_router.get(
    path='/childrens/',
    response_model=ResponseData[mb_schemes.MethodicalChaptersResponse],
    summary='Получить дочерние главы глав'
)
async def get_child_chapters(
    chapter_id: Annotated[Optional[int], Query(
        description="Id главы, детей которой нужно получить"
    )] = None,
    methodical_repo: MethodicalBookRepo = Depends(get_methodical_repo)
):

    chapters = await methodical_repo.get_data(
        row_filter={
            'parent_id': chapter_id
        }
    )

    return ResponseData(
        data=chapters,
        meta=Meta(total=len(chapters))
    )


@methodical_book_router.put(
    path='/file/',
    summary='Добавить/Обновить файл к главе'
)
async def chapter_upload_file(
    chapter_id: Annotated[int, Query(
        description="Id главы"
    )],
    file: Annotated[UploadFile, File(
        description="Файл для главы"
    )],
    methodical_repo: MethodicalBookRepo = Depends(get_methodical_repo)
):
    if not await file_manager.save_file(
            file=file,
            additional_path=AdditionalPath.METHODICAL_BOOKS_PATH
    ):
        logger.error(f'Возникла ошибка при сохранении файла методической книги. Файл {file.filename}')
        raise HTTPException(
            status_code=500,
            detail='Возникла ошибка при сохранении файла'
        )

    if not await methodical_repo.update_data(
        row_id=chapter_id,
        body={
            'file_path':  f'{AdditionalPath.METHODICAL_BOOKS_PATH.value}/{file.filename}',
        }
    ):
        logger.error(f'Возникла ошибка при обновлении файла методической книги. Файл {file.filename}')
        raise HTTPException(
            status_code=500,
            detail={'message': 'Ошибка сохранения'}
        )

    return JSONResponse(
        status_code=201,
        content={'message': 'Запись сохранена'}
    )

@methodical_book_router.get(
    path='/file/',
    summary='Получить файл главы'
)
async def get_chapter_file(
    chapter_id: Annotated[int, Query(
        description="Id главы"
    )],
    methodical_repo: MethodicalBookRepo = Depends(get_methodical_repo)
) -> Response:

    if not (chapter := await methodical_repo.get_data(
        row_ids=[chapter_id]
    )):
        logger.warning(f'Попытка получения несуществующей главы. ID главы: {chapter_id}')
        raise HTTPException(
            status_code=404,
            detail='Не найдена глава с указанным id'
        )

    if (filepath := chapter[0].file_path) is None:
        logger.warning(f'Попытка получения несуществующего файла. Путь к файлу: {filepath}')
        raise HTTPException(
            status_code=404,
            detail=f'Не найден связанный файл по пути {filepath}'
        )

    file = await file_manager.get_file(filepath)

    headers_data = {
        'file_type': file.suffix,
        'filename': urllib.parse.quote(file.filename.encode('utf-8'))
    }

    return Response(
        content=file.file_data,
        media_type=file.content_type,
        headers=headers_data
    )