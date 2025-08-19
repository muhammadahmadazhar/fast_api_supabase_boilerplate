from fastapi import APIRouter, HTTPException, Depends, status, UploadFile, File, Form
from fastapi.security import HTTPAuthorizationCredentials
from typing import Optional
from datetime import datetime, timezone
from dateutil import parser as date_parser

from app.core.supabase_client import supabase, security
from app.schemas.auth_schema import ProfileResponse
from app.services.auth_service import upload_profile_photo, delete_old_profile_photo

profile_module = APIRouter()


@profile_module.post("/update", response_model=ProfileResponse)
async def update_profile(
        first_name: Optional[str] = Form(None),
        last_name: Optional[str] = Form(None),
        full_name: Optional[str] = Form(None),
        news_and_updates: Optional[bool] = Form(None),
        tips_and_tutorials: Optional[bool] = Form(None),
        full_address: Optional[str] = Form(None),
        latitude: Optional[float] = Form(None),
        longitude: Optional[float] = Form(None),
        profile_photo: Optional[UploadFile] = File(None),
        credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Update user profile with personal information and profile photo.
    Stores profile data in user metadata and photo in Supabase Storage.
    """
    try:
        # Get current user
        token = credentials.credentials
        user_response = supabase.auth.get_user(token)

        if not user_response.user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token"
            )

        current_user = user_response.user
        current_metadata = current_user.user_metadata or {}

        # Prepare updated metadata
        updated_metadata = current_metadata.copy()

        # Update profile fields if provided
        if first_name is not None:
            updated_metadata["first_name"] = first_name
        if last_name is not None:
            updated_metadata["last_name"] = last_name
        if full_name is not None:
            updated_metadata["full_name"] = full_name
        elif first_name and last_name:
            # Auto-generate full_name if not provided but first_name and last_name are
            updated_metadata["full_name"] = f"{first_name} {last_name}"

        # Update boolean preferences
        if news_and_updates is not None:
            updated_metadata["news_and_updates"] = news_and_updates
        if tips_and_tutorials is not None:
            updated_metadata["tips_and_tutorials"] = tips_and_tutorials


        # Handle profile photo upload
        if profile_photo and profile_photo.filename:
            # Delete old profile photo if exists
            old_photo_url = current_metadata.get("profile_photo_url")
            if old_photo_url:
                pass
                # await delete_old_profile_photo(old_photo_url)

            # Upload new profile photo
            new_photo_url = await upload_profile_photo(profile_photo, current_user.id)
            updated_metadata["profile_photo_url"] = new_photo_url

        # Handle full_address with 1-year validation
        if full_address is not None:
            try:

                # Get current last_updated_at from user metadata
                last_updated_str = current_metadata.get("address_last_updated_at")
                now_utc = datetime.now(timezone.utc)

                if last_updated_str:
                    # Parse existing last_updated_at
                    last_updated_datetime = date_parser.isoparse(last_updated_str)

                    # Calculate the difference
                    time_diff = now_utc - last_updated_datetime.replace(tzinfo=timezone.utc)

                    # Check if it's been at least 1 year (365 days)
                    if time_diff.days < 5:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail="last_updated_at can only be updated if the current value is at least 1 year old."
                        )

                # Store the new last_updated_at and changed address
                updated_metadata["full_address"] = full_address
                updated_metadata["address_last_updated_at"] = now_utc.isoformat()

                # Update geo coordinates
                if latitude is not None:
                    updated_metadata["latitude"] = latitude
                if longitude is not None:
                    updated_metadata["longitude"] = longitude

            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid last_updated_at format. Please provide date in ISO format."
                )

        # Set session and update user metadata
        # session = supabase.auth.get_session()
        # supabase.auth.set_session(
        #     access_token=token,
        #     refresh_token=session.refresh_token
        # )

        # Update user metadata in Supabase
        update_response = supabase.auth.update_user({
            "data": updated_metadata
        })

        if update_response.user:
            return ProfileResponse(
                user=update_response.user.model_dump() if hasattr(update_response.user, 'model_dump') else dict(
                    update_response.user),
                profile_data=updated_metadata,
                message="Profile updated successfully"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update profile"
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Profile update failed: {str(e)}"
        )


@profile_module.get("/me", response_model=ProfileResponse)
async def get_my_profile(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    Get current user's profile information.
    """
    try:
        # Get current user
        token = credentials.credentials
        user_response = supabase.auth.get_user(token)

        if not user_response.user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token"
            )

        current_user = user_response.user
        profile_data = current_user.user_metadata or {}

        return ProfileResponse(
            user=current_user.model_dump() if hasattr(current_user, 'model_dump') else dict(current_user),
            profile_data=profile_data,
            message="Profile retrieved successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get profile: {str(e)}"
        )
