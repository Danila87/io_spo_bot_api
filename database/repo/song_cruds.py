from sqlalchemy.orm import joinedload

from app.database.db_connection import postgres_db

from sqlalchemy import select
from fuzzywuzzy import fuzz

from typing import (
    List, Optional,
)

from app.database.models import (
    CategorySong,
    Songs,
)

from app.database.repo.base import BaseRepo


class SongCruds(BaseRepo[Songs]):
    model = Songs

    async def get_songs(
            self,
            song_ids: Optional[List[int]] = None,
            category_id: Optional[int] = None,
    ):
        #query = select(self.model).join(self.model.rel_category).options(contains_eager(self.model.rel_category))
        query = select(self.model).options(joinedload(self.model.rel_category))
        if song_ids:
            query = query.filter(Songs.id.in_(song_ids))

        if category_id:
            query = query.filter(CategorySong.id==category_id)

        result = await self._session.scalars(query)

        return result.all()

    async def get_all_songs_by_category(
            self
    ) -> List[Songs]:

        async with postgres_db.db_session() as session:
            query = select(CategorySong).join(self.model, CategorySong.id == self.model.category, isouter=True)
            query_result = await session.execute(query)
            data = query_result.scalars().all()

            return data

    async def search_all_songs_by_title(
            self,
            title_song: str
    ) -> List[Songs]:

        all_songs = await self.get_data()

        return [song for song in all_songs if fuzz.WRatio(song.title, title_song) > 75]