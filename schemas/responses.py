from pydantic import BaseModel
from typing import List, TypeVar, Generic, Optional, Union

T = TypeVar("T")

class Meta(BaseModel):
    """
    Класс мета информации
    """
    total: int


class ResponseData(BaseModel, Generic[T]):
    """
    Класс для возврата данных при получении
    """
    data: List[T]
    message: Optional[str] = None
    meta: Optional[Meta] = None


class ResponseCreate(BaseModel, Generic[T]):
    """
    Класс для возврата данных при создании
    """
    data: Union[List[T], T]
    message: Optional[str] = 'Запись успешно создана.'
    meta: Optional[Meta] = None


class ResponseDelete(BaseModel, Generic[T]):
    """
    Класс для возврата данных при удалении
    """
    deleted_rows: List[T]
    message: Optional[str] = 'Запись успешно удалена'
    meta: Optional[Meta] = None

class ResponseUpdate(BaseModel, Generic[T]):
    """
    Класс для возврата данных при обновлении
    """
    updated_row: T
    message: Optional[str] = "Запись успешно обновлена"
    meta: Optional[Meta] = None

