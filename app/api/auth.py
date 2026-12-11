import os
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from fastapi.security import APIKeyCookie
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, StringConstraints

from ..schemas import AuthValidationResponse, ErrorResponse, User
from ..security import MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH
from ..services import auth
from ..services.users import DuplicateEmailError

COOKIE_NAME = "bayit_session"
SessionCookie = Annotated[str | None, Cookie(alias=COOKIE_NAME)]


class AuthRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                return await handler(request)
            except RequestValidationError as error:
                return JSONResponse(
                    status_code=422,
                    content={"detail": [
                        {"loc": item["loc"][:1], "type": item["type"]}
                        for item in error.errors()
                    ]},
                )

        return handle


router = APIRouter(
    prefix="/api/auth",
    tags=["auth"],
    route_class=AuthRoute,
)

AUTH_VALIDATION = {"model": AuthValidationResponse, "description": "Invalid registration or login fields"}


class LoginInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: SecretStr = Field(min_length=1, max_length=MAX_PASSWORD_LENGTH)


class RegisterInput(LoginInput):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    password: SecretStr = Field(min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)


def _secure_cookie(request: Request) -> bool:
    return request.url.scheme == "https" or os.getenv("BAYIT_SECURE_COOKIES") == "1"


def _set_session(response: Response, request: Request, token: str) -> None:
    response.set_cookie(
        COOKIE_NAME, token, max_age=auth.SESSION_SECONDS, httponly=True,
        secure=_secure_cookie(request),
        samesite="lax",
    )


@router.post(
    "/register",
    status_code=201,
    responses={
        409: {"model": ErrorResponse, "description": "Email is already registered"},
        422: AUTH_VALIDATION,
    },
)
def register(payload: RegisterInput, request: Request, response: Response) -> User:
    try:
        user, token = auth.register(payload.name, str(payload.email), payload.password.get_secret_value())
    except DuplicateEmailError as error:
        raise HTTPException(409, str(error)) from error
    _set_session(response, request, token)
    return user


@router.post(
    "/login",
    responses={
        401: {"model": ErrorResponse, "description": "Invalid email or password"},
        422: AUTH_VALIDATION,
    },
)
def login(payload: LoginInput, request: Request, response: Response) -> User:
    result = auth.login(str(payload.email), payload.password.get_secret_value())
    if result is None:
        raise HTTPException(401, "פרטי ההתחברות שגויים")
    user, token = result
    _set_session(response, request, token)
    return user


session_cookie = APIKeyCookie(name=COOKIE_NAME, auto_error=False)


def current_user(token: Annotated[str | None, Depends(session_cookie)]) -> User:
    user = auth.current_user(token) if token else None
    if user is None:
        raise HTTPException(401, "נדרשת התחברות")
    return user


@router.get("/me", responses={401: {"model": ErrorResponse, "description": "A valid session is required"}})
def me(user: Annotated[User, Depends(current_user)]) -> User:
    return user


@router.post("/logout", status_code=204)
def logout(request: Request, token: SessionCookie = None) -> Response:
    if token:
        auth.logout(token)
    response = Response(status_code=204)
    response.delete_cookie(COOKIE_NAME, httponly=True, secure=_secure_cookie(request), samesite="lax")
    return response
