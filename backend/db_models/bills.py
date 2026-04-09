from datetime import datetime
from uuid import uuid4, UUID

from sqlalchemy import ForeignKey, func, Enum as SQLEnum, SmallInteger, TIMESTAMP, Float
from sqlalchemy.dialects.postgresql import UUID as SQLUUID, JSONB, TEXT
from sqlalchemy.orm import Mapped, mapped_column
from enum import StrEnum

from backend.db_models.jobs import Jobs
from backend.db_models.images import ImageObjects
from backend.models.bill_keywords import UtilityType
from backend.config import MODEL
from backend.db_models.base import Base

"""
TODO: 
- Remove classifying? (since we create an entry after classifying)
  keep until we decide whether were using a job queue
- if we dont proceed with async processing, set page_start, page_end, and bill_type to nullable=False
"""
class BillStatusEnum(StrEnum):
    CLASSIFYING = 'classifying'
    AWAITING_CONFIRMATION = 'awaiting_confirmation'
    CONFIRMED = 'confirmed'
    PARSING = 'parsing'
    COMPLETE = 'complete'
    FAILED = 'failed'

class Bills(Base):
    __tablename__ = 'bills'

    id: Mapped[UUID] = mapped_column(SQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    job_id: Mapped[UUID] = mapped_column(SQLUUID(as_uuid=True), ForeignKey(Jobs.id, ondelete='CASCADE'), nullable=False)
    image_id: Mapped[UUID] = mapped_column(SQLUUID(as_uuid=True), ForeignKey(ImageObjects.id, ondelete='CASCADE'), nullable=False)
    bill_type_enum: Mapped[UtilityType] = mapped_column(SQLEnum(UtilityType), nullable=True)
    bill_type_confidence: Mapped[float] = mapped_column(Float, nullable=True)
    page_start: Mapped[int] = mapped_column(SmallInteger, nullable=True)
    page_end: Mapped[int] = mapped_column(SmallInteger, nullable=True)
    status: Mapped[BillStatusEnum] = mapped_column(SQLEnum(BillStatusEnum), nullable=False, default=BillStatusEnum.AWAITING_CONFIRMATION)
    error_message: Mapped[str] = mapped_column(TEXT, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    parsed_bill: Mapped[dict] = mapped_column(JSONB, nullable=True)
    model: Mapped[str] = mapped_column(TEXT, nullable=False, default=MODEL)

    def __repr__(self):
        return f"<ParsedBills(id={self.id}, job_id={self.job_id}, image_id={self.image_id}, bill_type_enum={self.bill_type_enum}, page_start={self.page_start}, page_end={self.page_end}, status={self.status})>"
