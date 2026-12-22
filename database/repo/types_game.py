from database.models import PiggyBankTypesGame
from database.repo.base import BaseRepo


class TypesGameRepo(BaseRepo):
    model = PiggyBankTypesGame