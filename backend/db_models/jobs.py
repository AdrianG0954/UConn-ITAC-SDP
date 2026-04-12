from uuid import uuid4, UUID
from enum import StrEnum
from datetime import datetime

from sqlalchemy import ForeignKey, func, Enum as SQLEnum, TIMESTAMP, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID as SQLUUID, TEXT
from backend.db_models.base import Base

from backend.db_models.users import Users

class JobStatusEnum(StrEnum):
    CLASSIFYING = 'classifying'
    CLASSIFIED = 'classified'
    PARSING = 'parsing'
    PARSED = 'parsed'
    ANALYZED = 'analyzed'
    FAILED = 'failed'

# TODO: updated is not correctly set (postgres doesnt support server_onupdate?)
class Jobs(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint("created_by", "company_code", name="uq_jobs_created_by_company_code"),
    )

    id: Mapped[UUID] = mapped_column(SQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(TEXT, nullable=False)
    created_by: Mapped[UUID] = mapped_column(SQLUUID(as_uuid=True), ForeignKey(Users.id, ondelete="CASCADE"), nullable=False)
    company_code: Mapped[str] = mapped_column(TEXT, nullable=False)
    status: Mapped[JobStatusEnum] = mapped_column(SQLEnum(JobStatusEnum), nullable=False, default=JobStatusEnum.CLASSIFYING)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)

    def __repr__(self):
        return f"<Jobs(id={self.id}, created_by={self.created_by}, company_code={self.company_code}, status={self.status})>"
