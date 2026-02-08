from sqlalchemy import Column, ForeignKey, func, Enum as SQLEnum, SmallInteger, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID, JSONB, TEXT
from sqlalchemy.ext.declarative import declarative_base
from enum import StrEnum

from backend.db_models.jobs import Jobs
from backend.db_models.image_objects import ImageObjects
from backend.models.bill_keywords import UtilityType

Base = declarative_base()
metadata = Base.metadata

class BillStatusEnum(StrEnum):
    CLASSIFYING = 'classifying'
    AWAITING_CONFIRMATION = 'awaiting_confirmation'
    PARSING = 'parsing'
    COMPLETE = 'complete'
    FAILED = 'failed'

class ParsedBills(Base):
    __tablename__ = 'parsed_bills'

    id = Column(UUID(as_uuid=True), primary_key=True)
    job_id = Column(UUID(as_uuid=True), ForeignKey(Jobs.id, ondelete='CASCADE'), nullable=False)
    image_id = Column(UUID(as_uuid=True), ForeignKey(ImageObjects.id, ondelete='CASCADE'), nullable=False)
    bill_type_enum = Column(SQLEnum(UtilityType), nullable=False)
    page_start = Column(SmallInteger, nullable=False)
    page_end = Column(SmallInteger, nullable=False)
    status = Column(SQLEnum(BillStatusEnum), nullable=False)
    error_message = Column(TEXT, nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), onupdate=func.now(), nullable=True)
    parsed_bill = Column(JSONB, nullable=True)
    model = Column(TEXT, nullable=False)

    def __repr__(self):
        return f"<ParsedBills(id={self.id}, job_id={self.job_id}, image_id={self.image_id}, bill_type_enum={self.bill_type_enum}, page_start={self.page_start}, page_end={self.page_end}, status={self.status})>"
