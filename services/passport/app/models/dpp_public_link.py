from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from app.db.database_postgre import Base


class DPPPublicLink(Base):
    """A passport its owner chose to show without login. The token is what the QR code carries."""
    __tablename__ = "dpp_public_links"

    dpp_id = Column(Integer, ForeignKey("dpps.id", ondelete="CASCADE"), primary_key=True)
    token = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
