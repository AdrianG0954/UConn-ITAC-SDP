from uuid import uuid4, UUID
from datetime import datetime
from enum import StrEnum

from sqlalchemy import func, TIMESTAMP, Enum as SQLEnum, Boolean, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID as SQLUUID, TEXT

from backend.db_models.base import Base
class RoleEnum(StrEnum):
    USER = 'user'
    ADMIN = 'admin'

class Users(Base):
    __tablename__ = 'users'

    id: Mapped[UUID] = mapped_column(SQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(TEXT, unique=True, nullable=False, index=True)
    first_name:  Mapped[str] = mapped_column(TEXT, nullable=False)
    last_name:  Mapped[str] = mapped_column(TEXT, nullable=False)
    password_hash: Mapped[str] = mapped_column(TEXT, nullable=False)
    role: Mapped[RoleEnum] = mapped_column(SQLEnum(RoleEnum), nullable=False, default=RoleEnum.USER)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable= False, default=False) 
    reset_password: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False) # Used to tell admin
    must_change_password: Mapped[bool] =  mapped_column(Boolean, nullable=False, default=False) 
    session_version: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)

    def __repr__(self):
        return f"<Users(id={self.id}, email={self.email})>"
        