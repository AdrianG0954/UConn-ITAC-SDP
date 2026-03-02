from uuid import uuid4, UUID
from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import ForeignKey, func, Integer, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID as SQLUUID, TEXT
from sqlalchemy.orm import declarative_base

from backend.db_models.jobs import Jobs
from backend.db_models.users import Users

Base = declarative_base()
metadata = Base.metadata

class ImageObjects(Base):
    __tablename__ = 'image_objects'

    id: Mapped[UUID] = mapped_column(SQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    job_id: Mapped[UUID] = mapped_column(SQLUUID(as_uuid=True), ForeignKey(Jobs.id, ondelete='CASCADE'), nullable=False)
    pdf_name: Mapped[str] = mapped_column(TEXT, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    uploaded_by: Mapped[UUID] = mapped_column(SQLUUID(as_uuid=True), ForeignKey(Users.id), nullable=False)
    object_key: Mapped[str] = mapped_column(TEXT, unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)

    def __repr__(self):
        return f"<ImageObjects(id={self.id}, job_id={self.job_id}, pdf_name={self.pdf_name})>"
