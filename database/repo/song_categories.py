from database.models import (
    CategorySong,
)

from database.repo.base import BaseRepo

class SongCategoryRepo(BaseRepo[CategorySong]):
    model = CategorySong