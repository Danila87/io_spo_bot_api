from app.common_lib.logger import logger_router
from app.database.db_connection import postgres_db

from app.schemas import pyggy_bank as pb_schemes

from sqlalchemy import select

from typing import (
    List,
    Dict
)

from app.database.models import (
    PiggyBankKTD,
    PiggyBankGroupsForKTD
)

from app.database import BaseCRUDs

class KTDCruds(BaseCRUDs):
    @classmethod
    async def insert_ktd_transaction(
            cls,
            ktds: List[pb_schemes.PiggyBankBaseStructureCreate]
    ) -> List[Dict]:
        new_ktds = []
        async with postgres_db.db_session() as session:

            try:
                async with session.begin():
                    for data in ktds:
                        item_data = PiggyBankKTD(
                            title=data.title,
                            description=data.description,
                        )

                        session.add(item_data)

                        session.add_all(
                            [
                                PiggyBankGroupsForKTD(
                                    group_id=g_id,
                                    ktd_id=item_data.id
                                ) for g_id in data.group_id
                            ]
                        )

                        await session.flush()
                        new_ktds.append(item_data.to_dict())

            except Exception as e:
                logger_router.error(f'Возникла неожиданная ошибка при создании КТД {e}')
                await session.rollback()

        return new_ktds

    @classmethod
    async def get_ktd_by_group(
            cls,
            group_id: int
    ) -> List[PiggyBankKTD]:

        async with postgres_db.db_session() as session:
            query = select(PiggyBankKTD).where(
                PiggyBankKTD.rel_groups.any(PiggyBankGroupsForKTD.group_id == group_id)
            )

            result = await session.execute(query)
            data = result.scalars().all()

            return data