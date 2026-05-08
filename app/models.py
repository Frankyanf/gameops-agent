from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Float, Text
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class BattleRecord(Base):
    __tablename__ = "battle_records"

    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(String(64), index=True, nullable=False)
    player = Column(String(64), index=True, nullable=False)
    event = Column(String(64), nullable=False)
    value = Column(Text, nullable=True)
    latency_ms = Column(Float, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
