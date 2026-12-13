from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint

from app.db.database_postgre import Base


class DPPComponent(Base):
    """Says that one passport's product is built into another's."""
    __tablename__ = "dpp_components"
    __table_args__ = (UniqueConstraint("parent_id", "child_id"),)

    id = Column(Integer, primary_key=True, index=True)
    parent_id = Column(Integer, ForeignKey("dpps.id", ondelete="CASCADE"), nullable=False, index=True)
    child_id = Column(Integer, ForeignKey("dpps.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String, nullable=False)  # what it is in the parent, e.g. "Motor"
    added_at = Column(DateTime, default=datetime.utcnow)
