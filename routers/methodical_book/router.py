import urllib.parse
from typing import Annotated, List, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.params import Body, Query
from starlette.responses import JSONResponse, Response

from app.common_lib.file_storage.file_manager import file_manager
from app.common_lib.logger import logger_router as logger
from app.database import models
from app.database import CRUDManagerSQL
from app.schemas import methodical_book as mb_schemes
from app.schemas.responses import Meta, ResponseCreate, ResponseData
from app.schemas.service import AdditionalPath

methodical_book_router = APIRouter(prefix='/methodical_book', tags=['methodical_book'])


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
    )] = False
):
    row_filter = {"parent_id": None} if is_only_parents else {}

    chapters = await CRUDManagerSQL.get_data(
        model=models.MethodicalBookChapters,
        row_id=chapter_ids,
        row_filter=row_filter
    )

    return ResponseData(
        data=chapters,
        meta=Meta(total=len(chapters))
    )


@methodical_book_router.get(
    path='/childrens/',
    response_model=ResponseData[mb_schemes.MethodicalChaptersResponse],
    summary='Получить дочерние главы глав'
)
async def get_child_chapters(
    chapter_id: Annotated[Optional[int], Query(
        description="Id главы, детей которой нужно получить"
    )] = None
):

    chapters = await CRUDManagerSQL.get_data(
        model=models.MethodicalBookChapters,
        row_filter={
            'parent_id': chapter_id
        }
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
):

    for chapter in chapters:
        if await CRUDManagerSQL.get_data(
            model=models.MethodicalBookChapters,
            row_filter={
                'title': chapter.title,
                'parent_id': chapter.parent_id
            }
        ):
            logger.warning(f'Попытка вставки существующей главы в БД. Глава: {chapter}')
            raise HTTPException(
                status_code=500,
                detail='Данная глава уже существует в БД'
            )

    if new_chapters := await CRUDManagerSQL.insert_data(
            model=models.MethodicalBookChapters,
            body=[chapter.model_dump() for chapter in chapters]
    ):
        return ResponseCreate(
            data=new_chapters,
            meta=Meta(total=len(new_chapters))
        )

    raise HTTPException(
        status_code=500,
        detail={'message': 'Ошибка сохранения'}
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
    )]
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

    if not await CRUDManagerSQL.update_data(
        model=models.MethodicalBookChapters,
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
    )]
) -> Response:

    if not (chapter := await CRUDManagerSQL.get_data(
        model=models.MethodicalBookChapters,
        row_id=chapter_id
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