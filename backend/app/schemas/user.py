from pydantic import BaseModel, Field, validator


class AuthRequest(BaseModel):
    email: str
    password: str = Field(min_length=8, max_length=128)

    @validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        email = value.strip().lower()
        if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
            raise ValueError("Enter a valid email address.")
        return email


class UserResponse(BaseModel):
    id: int
    email: str
    created_at: str


class AuthResponse(BaseModel):
    token: str
    user: UserResponse
