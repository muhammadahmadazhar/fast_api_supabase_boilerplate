import uuid

from fastapi import HTTPException, Depends, status, UploadFile, Response
from fastapi.security import HTTPAuthorizationCredentials

from app.core.supabase_client import supabase, security


# Cookie settings
COOKIE_SETTINGS = {
    "httponly": True,
    "secure": True,  # Set to False for local development without HTTPS
    "samesite": "lax",  # Can be 'strict', 'lax', or 'none' based on your needs
    "max_age": 60 * 60 * 24 * 7,  # 7 days in seconds
}

def set_auth_cookies(response: Response, session_data: dict):
    """Helper function to set authentication cookies"""
    if session_data:
        response.set_cookie(
            key="access_token",
            value=session_data.get("access_token"),
            **COOKIE_SETTINGS
        )
        response.set_cookie(
            key="refresh_token",
            value=session_data.get("refresh_token"),
            **COOKIE_SETTINGS
        )

def clear_auth_cookies(response: Response):
    """Helper function to clear authentication cookies"""
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/")


# Dependency to get current user from token
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        # Verify the JWT token with Supabase
        user_response = supabase.auth.get_user(token)

        if not user_response.user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token"
            )

        return user_response.user
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Authentication failed: {str(e)}"
        )


# Helper function to upload file to Supabase Storage
async def upload_profile_photo(file: UploadFile, user_id: str) -> str:
    """
    Upload profile photo to Supabase Storage and return the public URL
    """
    try:
        # Validate file type
        allowed_types = ['image/jpeg', 'image/png', 'image/jpg', 'image/webp']
        if file.content_type not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid file type. Only JPEG, PNG, and WebP are allowed."
            )

        # Validate file size (5MB max)
        file_content = await file.read()
        if len(file_content) > 5 * 1024 * 1024:  # 5MB
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File size too large. Maximum 5MB allowed."
            )

        # Generate unique filename
        file_extension = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
        unique_filename = f"{user_id}_{uuid.uuid4().hex[:8]}.{file_extension}"

        # Create the profiles bucket if it doesn't exist (do this once in Supabase dashboard)
        bucket_name = "civicq_bucket"
        directory_name = "profile_images"
        file_path = f"{directory_name}/{unique_filename}"

        # Upload file to Supabase Storage
        storage_response = supabase.storage.from_(bucket_name).upload(
            file_path,
            file_content,
            file_options={
                "content-type": file.content_type,
                "upsert": "true"  # Overwrite if exists
            }
        )

        if storage_response:
            # Get public URL
            public_url = supabase.storage.from_(bucket_name).get_public_url(file_path)
            return public_url
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to upload profile photo"
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Profile photo upload failed: {str(e)}"
        )


# Helper function to delete old profile photo
async def delete_old_profile_photo(photo_url: str):
    """
    Delete old profile photo from Supabase Storage
    """
    try:
        from urllib.parse import urlparse
        if photo_url and "civicq_bucket/profile_images/" in photo_url:
            # Extract file path from URL
            # file_path = photo_url.split("civicq_bucket/")[-1]
            parsed = urlparse(photo_url)
            file_path = parsed.path.split("civicq_bucket/")[-1]
            print('file_path__', file_path)
            supabase.storage.from_("civicq_bucket").remove([file_path])
    except Exception:
        # Ignore errors when deleting old photos
        pass


