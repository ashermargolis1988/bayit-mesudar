from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..schemas import ErrorResponse
from ..services.users import list_active_users
from .auth import current_user


class UserSummary(BaseModel):
    id: int
    name: str


router = APIRouter(
    prefix="/api/users",
    tags=["users"],
    dependencies=[Depends(current_user)],
    responses={401: {"model": ErrorResponse, "description": "A valid session is required"}},
)


@router.get("")
def list_users() -> list[UserSummary]:
    return [UserSummary(id=user.id, name=user.name) for user in list_active_users()]
