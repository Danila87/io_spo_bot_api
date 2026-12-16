from datetime import datetime, timedelta

from app.common_lib.logger import logger_router
from app.database.db_connection import postgres_db

from app.schemas.song_event import SongEventCreate, SongEventCreateWithSong

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from typing import (
    List,
    Union,
    Dict,
    Optional
)

from app.database.models import (
    SongEvents,
    SongsForSongsEvent
)

from app.database import BaseCRUDs

class SongEventCruds(BaseCRUDs):
    @classmethod
    async def insert_song_event(
        cls,
        song_events: List[SongEventCreateWithSong]
    ) -> List[Dict]:

        new_events = []

        async with postgres_db.db_session() as session:

            try:
                async with session.begin():

                    for song_event in song_events:
                        song_ids = song_event.song_ids if song_event.song_ids else []
                        song_event = SongEventCreate(
                            **song_event.model_dump()
                        )

                        song_event.end_dt = song_event.start_dt + timedelta(days=song_event.duration)

                        event_data = SongEvents(
                            **song_event.model_dump()
                        )

                        session.add(event_data)
                        await session.flush()

                        session.add_all(
                            [
                                SongsForSongsEvent(
                                    song_id=song_id,
                                    event_id=event_data.id
                                ) for song_id in song_ids
                            ]
                        )

                        new_events.append(event_data.to_dict())
                        await session.flush()

            except Exception as e:
                logger_router.error(f'Возникла неожиданная ошибка при создании КТД {e}')

        return new_events

    @classmethod
    async def get_song_event(
        cls,
        is_actual: bool = False,
        row_id: Optional[Union[int | List[int]]] = None,
    ):
        async with postgres_db.db_session() as session:
            query = select(SongEvents).options(
                selectinload(SongEvents.rel_songs)
            )

            if isinstance(row_id, List):
                query = query.filter(SongEvents.id.in_(row_id))

            elif isinstance(row_id, int):
                query = query.filter(SongEvents.id == row_id)

            if is_actual:
                query = query.filter(SongEvents.end_dt > datetime.now())

            result = await session.execute(query)
            data = result.scalars().all()

            return data
