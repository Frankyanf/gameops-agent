from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=64)


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=64)


class TokenResponse(BaseModel):
    token: str
    username: str


class CreateRoomResponse(BaseModel):
    room_id: str


class DiagnoseRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
