from typing import Any

from ..repositories import tasks as task_repository
from .users import get_user
from ..schemas import TaskCreate, TaskUpdate


class EmptyUpdateError(ValueError):
    pass


class InvalidAssigneeError(ValueError):
    pass


def _validate_assignee(user_id: int | None) -> None:
    if user_id is not None:
        user = get_user(user_id)
        if user is None or user.disabled_at is not None:
            raise InvalidAssigneeError("האחראי חייב להיות משתמש פעיל")


def list_tasks(status_filter: str | None = None) -> list[dict[str, Any]]:
    return task_repository.list_tasks(status_filter)


def create_task(payload: TaskCreate) -> dict[str, Any]:
    values = payload.model_dump(mode="json")
    values["title"] = payload.title.strip()
    _validate_assignee(payload.assignee_id)
    values["notes"] = payload.notes.strip()
    return task_repository.create_task(values)


def update_task(task_id: int, payload: TaskUpdate) -> dict[str, Any] | None:
    values = payload.model_dump(exclude_unset=True, mode="json")
    if not values:
        raise EmptyUpdateError("לא נשלחו שדות לעדכון")
    if values.get("title") is not None:
        values["title"] = values["title"].strip()
    _validate_assignee(payload.assignee_id)
    if values.get("notes") is not None:
        values["notes"] = values["notes"].strip()
    if values.get("status") == "done":
        values["completed_at"] = "CURRENT_TIMESTAMP"
    elif values.get("status") == "open":
        values["completed_at"] = None
    return task_repository.update_task(task_id, values)


def delete_task(task_id: int) -> bool:
    return task_repository.delete_task(task_id)

