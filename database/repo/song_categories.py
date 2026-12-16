from app.database.models import (
    CategorySong,
)

from app.database.repo.base import BaseRepo

class SongCategoryRepo(BaseRepo[CategorySong]):
    model = CategorySong