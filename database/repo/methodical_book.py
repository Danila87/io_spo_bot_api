from database.models import (
    MethodicalBookChapters
)

from database.repo.base import BaseRepo


class MethodicalBookRepo(BaseRepo[MethodicalBookChapters]):

    model = MethodicalBookChapters