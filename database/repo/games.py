from collections.abc import Sequence

from sqlalchemy import and_, insert, select
from sqlalchemy.orm import selectinload

from database.db_connection import postgres_db
from database.models import (
    PiggyBankGames,
    PiggyBankGroupForGame,
    PiggyBankTypesGamesForGame,
)
from database.repo.base import BaseRepo
from schemas import pyggy_bank as pb_schemes


class GameRepo(BaseRepo):
    model = PiggyBankGames

    async def insert_game_transaction(
        self, games: list[pb_schemes.PiggyBankGameCreate]
    ) -> Sequence[PiggyBankGames]:

        created_games = []

        for game in games:

            created_games.append(self.model(
                title=game.title,
                description=game.description,
                rel_groups_for_game=[
                    PiggyBankGroupForGame(group_id=group_id)
                    for group_id in game.group_id
                ],
                rel_types_for_game=[
                    PiggyBankTypesGamesForGame(type_id=type_id)
                    for type_id in game.type_id
                ]
            ))

        self._session.add_all(created_games)
        await self._session.flush()
        
        return created_games

    async def get_game_by_group_type(
        self, group_id: int, type_id: int
    ) -> Sequence[PiggyBankGames]:

        query = select(self.model).where(
            and_(
                self.model.rel_types_for_game.any(
                    PiggyBankTypesGamesForGame.type_id == type_id
                ),
                self.model.rel_groups_for_game.any(
                    PiggyBankGroupForGame.group_id == group_id
                ),
            )
        )

        result = await self._session.execute(query)
        data = result.scalars().all()

        return data

    async def check_available_game(
        self,
        title: str,
        type_ids: list[int],
        group_ids: list[int],
    ) -> pb_schemes.IntersectionGroupTypeIds:
        """
        Функция получает уже созданные type_id и group_id на игру.
        Сверяет с параметрами и если все созданные ids есть в параметрах, то считаем что такая игра уже есть
        """
        query = (
            select(self.model)
            .filter(self.model.title == title)
            .options(
                selectinload(self.model.rel_types_for_game),
                selectinload(self.model.rel_groups_for_game),
            )
        )

        result = await self._session.execute(query)
        data = result.scalars().first()

        if not data:
            return pb_schemes.IntersectionGroupTypeIds(group_ids=[], type_ids=[])

        available_group_ids = [row.group_id for row in data.rel_groups_for_game]
        available_type_ids = [row.type_id for row in data.rel_types_for_game]

        new_type_ids = list(set(available_type_ids).intersection(set(type_ids)))
        new_group_ids = list(set(available_group_ids).intersection(set(group_ids)))

        return pb_schemes.IntersectionGroupTypeIds(
            group_ids=new_group_ids, type_ids=new_type_ids
        )
