from datetime import datetime

from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship

from app.database import Base


class Location(Base):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)

    parent_id = Column(
	Integer,
	ForeignKey("locations.id"),
	nullable=True
    )

    parent = relationship(
	"Location",
	remote_side=[id]
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

class Box(Base):
    __tablename__ = "boxes"

    id = Column(Integer, primary_key=True)

    name = Column(String, nullable=False)

    notes = Column(String)

    photo_path = Column(String)

    nfc_id = Column(
	String,
	unique=True,
	nullable=False
    )

    location_id = Column(
        Integer,
        ForeignKey("locations.id"),
    	nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True)

    name = Column(String, nullable=False)

    description = Column(String)

    category = Column(String)

    photo_path = Column(String)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True)

    box_id = Column(
        Integer,
        ForeignKey("boxes.id")
    )

    product_id = Column(
        Integer,
        ForeignKey("products.id")
    )

    quantity = Column(Integer, nullable=False, default=0)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )
