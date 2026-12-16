from app.common_lib.logger import logger_router
from app.database.db_connection import postgres_db

from app.schemas import pyggy_bank as pb_schemes


from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload

from typing import (
    List,
    Dict,
)

from app.database.models import (
    PiggyBankGames,
    PiggyBankGroupForGame,
    PiggyBankTypesGamesForGame,
)

from app.database import BaseCRUDs

class GameCruds(BaseCRUDs):


    @classmethod
    async def insert_game_transaction(
            cls,
            games: List[pb_schemes.PiggyBankGameCreate]
    ) -> List[Dict]:
        new_games = []

        async with postgres_db.db_session() as session:

            try:
                async with session.begin():

                    for game in games:
                        game_data = PiggyBankGames(
                            title=game.title,
                            description=game.description
                        )

                        session.add(game_data)

                        session.add_all(
                            [
                                PiggyBankTypesGamesForGame(
                                    type_id=type_id,
                                    game_id=game_data.id
                                ) for type_id in game.type_id
                            ]
                        )

                        session.add_all(
                            [
                                PiggyBankGroupForGame(
                                    group_id=group_id,
                                    game_id=game_data.id
                                ) for group_id in game.group_id
                            ]
                        )
                        await session.flush()
                        new_games.append(game_data.to_dict())

                        await session.flush()

            except Exception as e:
                logger_router.error(f'Возникла ошибка при создании игры {e}')

        return new_games

    @classmethod
    async def get_game_by_group_type(
            cls,
            group_id: int,
            type_id: int
    ) -> List[PiggyBankGames]:

        async with postgres_db.db_session() as session:
            query = select(PiggyBankGames).where(
                and_(

                    PiggyBankGames.rel_types_for_game.any(PiggyBankTypesGamesForGame.type_id == type_id),
                    PiggyBankGames.rel_groups_for_game.any(PiggyBankGroupForGame.group_id == group_id)

                )
            )

            result = await session.execute(query)
            data = result.scalars().all()

            return data


    @classmethod
    async def check_available_game(
            cls,
            title: str,
            type_ids: List[int],
            group_ids: List[int],
    ) -> pb_schemes.IntersectionGroupTypeIds:
        '''
        Функция получает уже созданные type_id и group_id на игру.
        Сверяет с параметрами и если все созданные ids есть в параметрах, то считаем что такая игра уже есть
        '''
        async with postgres_db.db_session() as session:

            query = select(PiggyBankGames).filter(PiggyBankGames.title == title).options(
                selectinload(PiggyBankGames.rel_types_for_game),
                selectinload(PiggyBankGames.rel_groups_for_game),
            )

            result = await session.execute(query)
            data = result.scalars().first()

            if not data:
                return pb_schemes.IntersectionGroupTypeIds (
                group_ids=[],
                type_ids=[]
            )

            available_group_ids = [row.group_id for row in data.rel_groups_for_game]
            available_type_ids = [row.type_id for row in data.rel_types_for_game]

            new_type_ids = list(set(available_type_ids).intersection(set(type_ids)))
            new_group_ids = list(set(available_group_ids).intersection(set(group_ids)))

            return pb_schemes.IntersectionGroupTypeIds(
                group_ids=new_group_ids,
                type_ids=new_type_ids
            )
