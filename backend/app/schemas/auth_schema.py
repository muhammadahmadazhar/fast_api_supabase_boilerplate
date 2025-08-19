from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any


# Pydantic models
class UserSignUp(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class EmailResend(BaseModel):
    email: EmailStr

class PasswordReset(BaseModel):
    email: EmailStr

class PasswordUpdate(BaseModel):
    password: str

class TokenRefresh(BaseModel):
    refresh_token: str

# Response models
class AuthResponse(BaseModel):
    user: Optional[Dict[str, Any]]
    session: Optional[Dict[str, Any]]
    message: str

class MessageResponse(BaseModel):
    message: str

class ProfileResponse(BaseModel):
    user: Dict[str, Any]
    profile_data: Dict[str, Any]
    message: str