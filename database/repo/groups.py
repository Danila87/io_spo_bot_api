from database.models import PiggyBankGroups
from database.repo.base import BaseRepo


class GroupsRepo(BaseRepo):
    model = PiggyBankGroups