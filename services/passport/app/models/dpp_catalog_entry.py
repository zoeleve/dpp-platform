from sqlalchemy import Column, ForeignKey, Integer

from app.db.database_postgre import Base


class DPPCatalogEntry(Base):
    """A passport its owner put in the public list. Without a row it is reached only
    by its QR code or exact product ID."""
    __tablename__ = "dpp_catalog_entries"

    dpp_id = Column(Integer, ForeignKey("dpps.id", ondelete="CASCADE"), primary_key=True)
