from sqlalchemy import Column, ForeignKey, func, Integer, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID, JSONB, TEXT
from sqlalchemy.ext.declarative import declarative_base

from backend.db_models.jobs import Jobs
from backend.db_models.users import Users

Base = declarative_base()
metadata = Base.metadata

class ImageObjects(Base):
    __tablename__ = 'image_objects'

    id = Column(UUID(as_uuid=True), primary_key=True)
    job_id = Column(UUID(as_uuid=True), ForeignKey(Jobs.id, ondelete='CASCADE'), nullable=False)
    pdf_name = Column(TEXT, nullable=False)
    size_bytes = Column(Integer, nullable=False)
    uploaded_by = Column(UUID(as_uuid=True), ForeignKey(Users.id), nullable=False)
    object_key = Column(TEXT, nullable=False)
    checksum = Column(TEXT, nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)

    def __repr__(self):
        return f"<ImageObjects(id={self.id}, job_id={self.job_id}, pdf_name={self.pdf_name})>"
