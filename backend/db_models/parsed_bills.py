from datetime import datetime
from uuid import uuid4

from sqlalchemy import ForeignKey, func, Table, Enum as SQLEnum, SmallInteger, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID, JSONB, TEXT
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Mapped, mapped_column
from enum import StrEnum

from backend.db_models.jobs import Jobs
from backend.db_models.image_objects import ImageObjects
from backend.models.bill_keywords import UtilityType
from backend.config import MODEL

Base = declarative_base()
metadata = Base.metadata

"""
TODO: 
- Remove classifying? (since we create an entry after classifying)
  keep until we decide whether were using a job queue
- do we want to add 'retryable' here?
"""
class BillStatusEnum(StrEnum):
    CLASSIFYING = 'classifying'
    AWAITING_CONFIRMATION = 'awaiting_confirmation'
    CONFIRMED = 'confirmed'
    PARSING = 'parsing'
    COMPLETE = 'complete'
    FAILED = 'failed'

class ParsedBills(Base):
    __tablename__ = 'parsed_bills'

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    job_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey(Jobs.id, ondelete='CASCADE'), nullable=False)
    image_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey(ImageObjects.id, ondelete='CASCADE'), nullable=False)
    bill_type_enum: Mapped[UtilityType] = mapped_column(SQLEnum(UtilityType), nullable=True)
    page_start: Mapped[int] = mapped_column(SmallInteger, nullable=True)
    page_end: Mapped[int] = mapped_column(SmallInteger, nullable=True)
    status: Mapped[BillStatusEnum] = mapped_column(SQLEnum(BillStatusEnum), nullable=False, default=BillStatusEnum.AWAITING_CONFIRMATION)
    error_message: Mapped[str] = mapped_column(TEXT, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), server_onupdate=func.now(), nullable=False)
    parsed_bill: Mapped[dict] = mapped_column(JSONB, nullable=True)
    model: Mapped[str] = mapped_column(TEXT, nullable=False, default=MODEL)

    def __repr__(self):
        return f"<ParsedBills(id={self.id}, job_id={self.job_id}, image_id={self.image_id}, bill_type_enum={self.bill_type_enum}, page_start={self.page_start}, page_end={self.page_end}, status={self.status})>"
