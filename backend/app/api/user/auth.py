from fastapi import APIRouter, HTTPException, Depends, status, Response, UploadFile, File, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from supabase import create_client, Client
from typing import Optional, Dict, Any
import os
from datetime import datetime, timezone
from dateutil import parser as date_parser

from app.core.supabase_client import supabase, security
from app.schemas.auth_schema import AuthResponse, UserSignUp, UserLogin, MessageResponse, EmailResend, PasswordReset, \
    PasswordUpdate, TokenRefresh, ProfileResponse
from app.services.auth_service import get_current_user, set_auth_cookies, clear_auth_cookies

auth_module = APIRouter()

@auth_module.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def signup(user_data: UserSignUp):
    """
    Sign up a new user with email and password.
    This will send a confirmation email to the user.
    """
    try:
        # Prepare user metadata
        user_metadata = user_data.metadata or {}
        if user_data.full_name:
            user_metadata["full_name"] = user_data.full_name

        now_utc = datetime.now(timezone.utc)
        user_metadata["date_joined_at"] = now_utc.isoformat()

        # Sign up user with Supabase
        auth_response = supabase.auth.sign_up({
            "email": user_data.email,
            "password": user_data.password,
            "options": {
                "data": user_metadata
            }
        })

        if auth_response.user:
            return AuthResponse(
                user=auth_response.user.model_dump() if hasattr(auth_response.user, 'model_dump') else dict(auth_response.user),
                session=auth_response.session.model_dump() if auth_response.session and hasattr(auth_response.session, 'model_dump') else (dict(auth_response.session) if auth_response.session else None),
                message="User created successfully. Please check your email for confirmation link."
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create user"
            )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Signup failed: {str(e)}"
        )



@auth_module.post("/login", response_model=AuthResponse)
async def login(user_credentials: UserLogin, response: Response):
    """
    Login user with email and password.
    Returns access token and user information.
    """
    try:
        # Sign in user with Supabase
        auth_response = supabase.auth.sign_in_with_password({
            "email": user_credentials.email,
            "password": user_credentials.password
        })

        if auth_response.user and auth_response.session:

            session_dict = auth_response.session.model_dump() if hasattr(auth_response.session, 'model_dump') else dict(
                auth_response.session)
            set_auth_cookies(response, session_dict)

            return AuthResponse(
                user=auth_response.user.model_dump() if hasattr(auth_response.user, 'model_dump') else dict(auth_response.user),
                session=auth_response.session.model_dump() if hasattr(auth_response.session, 'model_dump') else dict(auth_response.session),
                message="Login successful"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Login failed: {str(e)}"
        )

@auth_module.post("/logout", response_model=MessageResponse)
async def logout(response: Response, current_user = Depends(get_current_user)):
    """
    Logout current user and invalidate session.
    """
    try:
        supabase.auth.sign_out()
        clear_auth_cookies(response)
        return MessageResponse(message="Logout successful")
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Logout failed: {str(e)}"
        )


@auth_module.post("/resend-confirmation", response_model=MessageResponse)
async def resend_confirmation_email(email_data: EmailResend):
    """
    Resend email confirmation for account activation.
    """
    try:
        supabase.auth.resend({
            "type": "signup",
            "email": email_data.email
        })

        return MessageResponse(
            message="Confirmation email sent successfully"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to resend confirmation email: {str(e)}"
        )


@auth_module.post("/reset-password", response_model=MessageResponse)
async def reset_password(email_data: PasswordReset):
    """
    Send password reset email to user.
    """
    try:
        supabase.auth.reset_password_email(email_data.email)

        return MessageResponse(
            message="Password reset email sent successfully"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to send password reset email: {str(e)}"
        )


@auth_module.post("/update-password", response_model=MessageResponse)
async def update_password(
        password_data: PasswordUpdate,
        current_user=Depends(get_current_user)
):
    """
    Update user password (requires authentication).
    """
    try:
        supabase.auth.update_user({
            "password": password_data.password
        })

        return MessageResponse(message="Password updated successfully")
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to update password: {str(e)}"
        )


@auth_module.post("/auth/refresh-token", response_model=AuthResponse)
async def refresh_token(token_data: TokenRefresh, response: Response):
    """
    Refresh access token using refresh token.
    """
    try:
        auth_response = supabase.auth.refresh_session(token_data.refresh_token)

        if auth_response.session:
            # Update cookies with new tokens
            session_dict = auth_response.session.model_dump() if hasattr(auth_response.session, 'model_dump') else dict(auth_response.session)
            set_auth_cookies(response, session_dict)

            return AuthResponse(
                user=auth_response.user.model_dump() if auth_response.user and hasattr(auth_response.user,
                                                                                       'model_dump') else (
                    dict(auth_response.user) if auth_response.user else None),
                session=auth_response.session.model_dump() if hasattr(auth_response.session, 'model_dump') else dict(
                    auth_response.session),
                message="Token refreshed successfully"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token refresh failed: {str(e)}"
        )


@auth_module.get("/auth/verify-email")
async def verify_email(token: str, type: str = "signup"):
    """
    Verify email confirmation token.
    This endpoint is typically called from the email confirmation link.
    """
    try:
        auth_response = supabase.auth.verify_otp({
            "token_hash": token,
            "type": type
        })

        if auth_response.user:
            return {
                "user": auth_response.user.model_dump() if hasattr(auth_response.user, 'model_dump') else dict(
                    auth_response.user),
                "session": auth_response.session.model_dump() if auth_response.session and hasattr(
                    auth_response.session, 'model_dump') else (
                    dict(auth_response.session) if auth_response.session else None),
                "message": "Email verified successfully"
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification token"
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email verification failed: {str(e)}"
        )
