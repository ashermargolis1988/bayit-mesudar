from fastapi import APIRouter, Depends, HTTPException, Response, status

from ..schemas import ErrorResponse, Task, TaskCreate, TaskUpdate, TaskValidationResponse
from ..services import tasks as task_service
from .auth import current_user


router = APIRouter(
    prefix="/api/tasks",
    tags=["tasks"],
    dependencies=[Depends(current_user)],
    responses={401: {"model": ErrorResponse, "description": "A valid session is required"}},
)

TASK_NOT_FOUND = {"model": ErrorResponse, "description": "Task does not exist"}
TASK_VALIDATION = {"model": TaskValidationResponse, "description": "Invalid task fields or assignee"}


@router.get("", response_model=list[Task])
def list_tasks(status_filter: str | None = None) -> list[dict]:
    return task_service.list_tasks(status_filter)


@router.post("", response_model=Task, status_code=status.HTTP_201_CREATED, responses={422: TASK_VALIDATION})
def create_task(payload: TaskCreate) -> dict:
    try:
        return task_service.create_task(payload)
    except task_service.InvalidAssigneeError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.patch(
    "/{task_id}",
    response_model=Task,
    responses={
        400: {"model": ErrorResponse, "description": "No fields were provided"},
        404: TASK_NOT_FOUND,
        422: TASK_VALIDATION,
    },
)
def update_task(task_id: int, payload: TaskUpdate) -> dict:
    try:
        task = task_service.update_task(task_id, payload)
    except task_service.EmptyUpdateError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except task_service.InvalidAssigneeError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    if task is None:
        raise HTTPException(status_code=404, detail="המשימה לא נמצאה")
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT, responses={404: TASK_NOT_FOUND})
def delete_task(task_id: int) -> Response:
    if not task_service.delete_task(task_id):
        raise HTTPException(status_code=404, detail="המשימה לא נמצאה")
    return Response(status_code=status.HTTP_204_NO_CONTENT)

