from datetime import date, datetime

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB

from app.db.database_postgre import Base


class DPPEvent(Base):
    """One entry in the history of a passport. Entries are only ever added."""
    __tablename__ = "dpp_events"

    id = Column(Integer, primary_key=True)
    dpp_id = Column(Integer, ForeignKey("dpps.id", ondelete="CASCADE"), index=True, nullable=False)

    event_type = Column(String, nullable=False)
    occurred_on = Column(Date, default=date.today, nullable=False)
    recorded_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Who recorded it, as their token said at the time
    actor_id = Column(Integer, nullable=False)
    actor_name = Column(String, nullable=False)
    actor_subrole = Column(String, nullable=True)

    location = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    changes = Column(JSONB, nullable=True)  # [{"field", "old", "new"}] for edits
