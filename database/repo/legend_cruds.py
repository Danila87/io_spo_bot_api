from app.common_lib.logger import logger_router
from app.database.db_connection import postgres_db

from app.schemas import pyggy_bank as pb_schemes


from sqlalchemy import select

from typing import (
    List,
    Dict,
)

from app.database.models import (
    PiggyBankLegends,
    PiggyBankGroupsForLegend,
)

from app.database import BaseCRUDs

class LegendCruds(BaseCRUDs):

    @classmethod
    async def insert_legend_transaction(
            cls,
            legends: List[pb_schemes.PiggyBankBaseStructureCreate]
    ) -> List[Dict]:
        new_legends = []
        async with postgres_db.db_session() as session:

            try:
                async with session.begin():
                    for data in legends:
                        item_data = PiggyBankLegends(
                            title=data.title,
                            description=data.description,
                        )

                        session.add(item_data)

                        session.add_all(
                            [
                                PiggyBankGroupsForLegend(
                                    group_id=g_id,
                                    legend_id=item_data.id
                                )
                                for g_id in data.group_id
                            ]
                        )

                        await session.flush()
                        new_legends.append(item_data.to_dict())

            except Exception as e:
                logger_router.error(f'При создании легенды возникла ошибка: {e}')

        return new_legends

    @classmethod
    async def get_legends_by_group(
            cls,
            group_id: int
    ) -> List[PiggyBankLegends]:

        async with postgres_db.db_session() as session:
            query = select(PiggyBankLegends).where(
                PiggyBankLegends.rel_groups.any(PiggyBankGroupsForLegend.group_id == group_id)
            )

            result = await session.execute(query)
            data = result.scalars().all()

            return data