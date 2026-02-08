from enum import StrEnum

from sqlalchemy import Column, ForeignKey, func, SmallInteger, Enum as SQLEnum, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID, TEXT
from sqlalchemy.ext.declarative import declarative_base

from backend.db_models.users import Users

Base = declarative_base()
metadata = Base.metadata

class JobStatusEnum(StrEnum):
    CLASSIFYING = 'classifying'
    AWAITING_CONFIRMATION = 'awaiting_confirmation'
    PARSING = 'parsing'
    COMPLETE = 'complete'
    FAILED = 'failed'

# TODO: are created_by + year + company_code unique together?
class Jobs(Base):
    __tablename__ = 'jobs'

    id = Column(UUID(as_uuid=True), primary_key=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey(Users.id), nullable=False)
    year = Column(SmallInteger, nullable=False)
    company_code = Column(TEXT, nullable=False)
    status = Column(SQLEnum(JobStatusEnum), nullable=False, default=JobStatusEnum.CLASSIFYING)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), onupdate=func.now(), nullable=True)

    def __repr__(self):
        return f"<Jobs(id={self.id}, created_by={self.created_by}, year={self.year}, company_code={self.company_code}, status={self.status})>"
