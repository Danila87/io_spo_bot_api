from typing import Dict, Generic, List, Optional, Type, TypeVar, Union

from sqlalchemy import delete, inspect, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import (
    Base,
    # Songs,
    # PiggyBankKTD,
    # PiggyBankLegends,
    # PiggyBankGames,
    # RequestTypes,
    # Requests,
)

ModelT = TypeVar('ModelT', bound=Base)


class BaseRepo(Generic[ModelT]):

    model: Type[ModelT]

    def __init__(
            self,
            session: AsyncSession
    ):
        self._session: Optional[AsyncSession] = session

    def get_primary_key(
            self,
    ):
        name_primary_key = (inspect(self.model)).primary_key[0].key
        return getattr(self.model, name_primary_key)

    def get_model_columns(
            self,
    ):
        inspector = inspect(self.model)
        keys = inspector.columns.keys()

        return keys

    def check_body(
            self,
            body: Union[List[Dict], Dict]
    ) -> List[str]:
        """
        Проверяет наличие переданных ключей в модели
        """
        model_keys = self.get_model_columns()
        error_keys = []

        if isinstance(body, List):
            for row in body:
                error_keys.extend([key for key, value in row.items() if key not in model_keys])
        else:
            error_keys.extend([key for key, value in body.items() if key not in model_keys])

        return error_keys

    async def get_data_by_ids(
            self,
            row_ids: List[int],
    ) -> ModelT:
        primary_key = self.get_primary_key()

        query = select(self.model).filter(primary_key.in_(row_ids))
        result = await self._session.scalars(query)

        return result.all()


    async def get_data(
            self,
            row_ids: Optional[List[int]] = None,
            row_filter: Optional[Dict] = None,
            limit: Optional[int] = None,
            offset: Optional[int] = None
    ):
        primary_key = self.get_primary_key()

        query = select(self.model)

        if row_ids:
            query = query.filter(primary_key.in_(row_ids))

        if row_filter:
            query = query.filter_by(**row_filter)

        if limit and offset:
            query = query.limit(limit).offset(offset)

        query = query.order_by(primary_key)

        data = await self._session.scalars(query)

        return data.all()

    async def delete_data(
            self,
            row_ids: List[int],
    ) -> List[ModelT]:
        primary_key = self.get_primary_key()

        query = delete(self.model).where(primary_key.in_(row_ids)).returning(self.model)

        deleted = await self._session.scalars(query)

        await self._session.flush()

        return deleted.all()

    async def insert_data(
            self,
            body: Union[List[Dict], Dict]
    ) -> List[ModelT]:
        data = [self.model(**item) for item in (body if isinstance(body, list) else [body])]

        self._session.add_all(data)
        await self._session.flush()

        return data

    async def update_data(
            self,
            row_id: int,
            body: Dict
    ) -> ModelT:
        primary_key = self.get_primary_key()

        if primary_key.name not in body.keys():
            raise KeyError("Не найден первичный ключ в данных")

        body.pop(primary_key.name)

        query = update(self.model).where(primary_key == row_id).values(**body).returning(self.model)

        result = await self._session.scalars(query)

        return result.first()

    # @classmethod
    # async def search_by_title(
    #         cls,
    #         title_search
    # ) -> Dict:
    #     async def get_data_with_key(key, model, column_view):
    #         # Получаем данные а затем фильтруем их по поисковой строке
    #         data = await cls.get_data()
    #         filtered_data = [row for row in data if fuzz.WRatio(getattr(row, column_view).lower(), title_search) > 60]
    #
    #         return key, filtered_data
    #
    #     models_search = {
    #         'songs': {'model': Songs, 'column_view': 'title'},
    #         'ktds': {'model': PiggyBankKTD, 'column_view': 'title'},
    #         'legends': {'model': PiggyBankLegends, 'column_view': 'title'},
    #         'games': {'model': PiggyBankGames, 'column_view': 'title'}
    #     }
    #
    #     tasks = [
    #         get_data_with_key(
    #             key=key,
    #             model=model_data['model'],
    #             column_view=model_data['column_view']
    #         )
    #         for key, model_data in models_search.items()
    #     ]
    #
    #     result = dict(await asyncio.gather(*tasks))
    #
    #     # Перед возвратом удаляем пустые ключи
    #     return result
    #
    # @classmethod
    # async def insert_request(
    #         cls,
    #         request_type_title: str,
    #         body: Union[List[RequestCreate], RequestCreate]
    # ):
    #     if not (request_type := await cls.get_data(
    #         model=RequestTypes,
    #         row_filter={
    #             'title': request_type_title
    #         }
    #     )):
    #         return
    #
    #     if isinstance(body, Dict):
    #         body = [body]
    #
    #
    #     for request in body:
    #         request_data = dict(request)
    #         request_data['id_request_type'] = request_type[0].id
    #
    #         await cls.insert_data(
    #             model=Requests,
    #             body=request_data
    #         )
