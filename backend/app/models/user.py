# models.py
import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Boolean, Text, JSON, Numeric
from sqlalchemy.dialects.postgresql import UUID
from app.models.common import CommonModel


class User(CommonModel):
    __tablename__ = "user"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    first_name = Column(String(100))
    last_name = Column(String(100))
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    is_superuser = Column(Boolean, default=False)
    profile_photo_url = Column(Text)
    address = Column(Text)
    city = Column(String(10))
    state = Column(String(2))
    zip_code = Column(String(10))
    district = Column(String(10))
    notification_preferences = Column(JSON, default={})

# class Representative(Base):
#     __tablename__ = "representatives"
#
#     id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
#     bioguide_id = Column(String(50), unique=True, index=True)
#     first_name = Column(String(100), nullable=False)
#     last_name = Column(String(100), nullable=False)
#     party = Column(String(50))
#     state = Column(String(2))
#     district = Column(String(10))
#     chamber = Column(String(20))  # House or Senate
#     title = Column(String(100))
#     profile_photo_url = Column(Text)
#     phone = Column(String(20))
#     email = Column(String)
#     office_address = Column(Text)
#     contact_info = Column(JSON, default={})
#     fiscal_score = Column(Numeric(5, 2))
#     social_score = Column(Numeric(5, 2))
#     active = Column(Boolean, default=True)
#     created_at = Column(DateTime, default=datetime.utcnow)
#     updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)