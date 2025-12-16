from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    personality = relationship("Personality", uselist=False, back_populates="user")
    messages = relationship("Message", back_populates="user")

class Personality(Base):
    __tablename__ = "personalities"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    # atributos simples que controlan el estilo: curiosidad, paciencia, directness, creativity
    attrs = Column(JSON, default={"curiosity": 0.5, "patience": 0.5, "directness": 0.5, "creativity": 0.5})
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="personality")

class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    role = Column(String, index=True)  # "user" o "agent"
    text = Column(Text)
    metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="messages")

class Snippet(Base):
    __tablename__ = "snippets"
    id = Column(Integer, primary_key=True, index=True)
    domain = Column(String, index=True)  # e.g., "luau", "python", "explain"
    title = Column(String)
    tags = Column(JSON, default=[])
    content = Column(Text)  # code template or explanation
    description = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)