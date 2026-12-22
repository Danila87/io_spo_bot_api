from collections.abc import Sequence

from common_lib.logger import logger_router
from database.db_connection import postgres_db

from schemas import pyggy_bank as pb_schemes

from sqlalchemy import select

from typing import (
    List,
    Dict
)

from database.models import (
    PiggyBankKTD,
    PiggyBankGroupsForKTD
)

from database.repo.base import BaseRepo

class KTDRepo(BaseRepo[PiggyBankKTD]):

    model = PiggyBankKTD

    async def insert_ktd_transaction(
        self,
        ktds: List[pb_schemes.PiggyBankBaseStructureCreate]
    ) -> Sequence[PiggyBankKTD]:
        new_ktds = []
        
        for data in ktds:
            new_ktds.append(
                self.model(
                    title=data.title,
                    description=data.description,
                    rel_groups=[
                        PiggyBankGroupsForKTD(group_id=group_id)
                        for group_id in data.group_id
                    ]
                )
            )

        self._session.add_all(new_ktds)
        await self._session.flush()

        return new_ktds

    async def get_ktd_by_group(
            self,
            group_id: int
    ) -> Sequence[PiggyBankKTD]:

        query = select(self.model).where(
            self.model.rel_groups.any(PiggyBankGroupsForKTD.group_id == group_id)
        )

        result = await self._session.execute(query)
        data = result.scalars().all()

        return data