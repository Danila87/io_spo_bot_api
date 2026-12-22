from collections.abc import Sequence

from schemas import pyggy_bank as pb_schemes


from sqlalchemy import select

from database.models import (
    PiggyBankLegends,
    PiggyBankGroupsForLegend,
)

from database.repo.base import BaseRepo


class LegendsRepo(BaseRepo[PiggyBankLegends]):

    model = PiggyBankLegends

    async def insert_legend_transaction(
        self,
        legends: list[pb_schemes.PiggyBankBaseStructureCreate]
    ) -> Sequence[PiggyBankLegends]:
        new_legends = []

        for data in legends:
            new_legends.append(
                self.model(
                    title=data.title,
                    description=data.description,
                    rel_groups=[
                        PiggyBankGroupsForLegend(group_id=group_id)
                        for group_id in data.group_id
                    ]
                )
            )

        self._session.add_all(new_legends)
        await self._session.flush()

        return new_legends

    async def get_legends_by_group(
            self,
            group_id: int
    ) -> Sequence[PiggyBankLegends]:

        query = select(self.model).where(
            self.model.rel_groups.any(PiggyBankGroupsForLegend.group_id == group_id)
        )

        result = await self._session.execute(query)
        data = result.scalars().all()

        return data