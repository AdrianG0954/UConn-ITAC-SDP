from uuid import uuid4, UUID
from datetime import datetime

from sqlalchemy import ForeignKey, func, Enum as SQLEnum, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID as SQLUUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, declarative_base

from backend.db_models.jobs import Jobs
from backend.models.bill_keywords import UtilityType

Base = declarative_base()
metadata = Base.metadata


class Analysis(Base):
    __tablename__ = "analysis"

    id: Mapped[UUID] = mapped_column(SQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    job_id: Mapped[UUID] = mapped_column(SQLUUID(as_uuid=True), ForeignKey(Jobs.id, ondelete='CASCADE'), nullable=False)
    utility_type: Mapped[UtilityType] = mapped_column(SQLEnum(UtilityType), nullable=False)
    result: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), server_onupdate=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<Analysis(id={self.id}, job_id={self.job_id}, utility_type={self.utility_type})>"