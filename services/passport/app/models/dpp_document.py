from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from app.db.database_postgre import Base


class DPPDocument(Base):
    """A file attached to a passport: declaration of conformity, manual, certificate."""
    __tablename__ = "dpp_documents"

    id = Column(Integer, primary_key=True, index=True)
    dpp_id = Column(Integer, ForeignKey("dpps.id", ondelete="CASCADE"), nullable=False, index=True)
    kind = Column(String, nullable=False)
    title = Column(String, nullable=False)
    visibility = Column(String, nullable=False)
    filename = Column(String, nullable=False)     # as offered to whoever downloads it
    stored_name = Column(String, nullable=False)  # on disk, chosen by us
    content_type = Column(String, nullable=False)
    size = Column(Integer, nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
