from uuid import uuid4, UUID
from enum import StrEnum
from datetime import datetime

from sqlalchemy import ForeignKey, func, SmallInteger, Enum as SQLEnum, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID as SQLUUID, TEXT
from sqlalchemy.orm import declarative_base

from backend.db_models.users import Users

Base = declarative_base()
metadata = Base.metadata

class JobStatusEnum(StrEnum):
    CLASSIFYING = 'classifying'
    CLASSIFIED = 'classified'
    PARSING = 'parsing'
    PARSED = 'parsed'
    COMPLETE = 'complete'
    FAILED = 'failed'

# TODO: are created_by + year + company_code unique together?
# TODO: updated is not correctly set (postgres doesnt support server_onupdate?)
class Jobs(Base):
    __tablename__ = 'jobs'

    id: Mapped[UUID] = mapped_column(SQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(TEXT, nullable=False)
    created_by: Mapped[UUID] = mapped_column(SQLUUID(as_uuid=True), ForeignKey(Users.id), nullable=False)
    year: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    company_code: Mapped[str] = mapped_column(TEXT, nullable=False)
    status: Mapped[JobStatusEnum] = mapped_column(SQLEnum(JobStatusEnum), nullable=False, default=JobStatusEnum.CLASSIFYING)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), server_onupdate=func.now(), nullable=False)

    def __repr__(self):
        return f"<Jobs(id={self.id}, created_by={self.created_by}, year={self.year}, company_code={self.company_code}, status={self.status})>"
