from sqlalchemy import Column, Integer, String, Boolean, Float, JSON, ForeignKey
from sqlalchemy.orm import relationship
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    is_subscribed = Column(Boolean, default=False)

    user_soul_relations = relationship("UserSoulRelation", back_populates="user")


class Soul(Base):
    __tablename__ = "souls"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    avatar_url = Column(String, nullable=True)
    system_prompt = Column(String, nullable=False)
    tags = Column(JSON, nullable=True)

    user_soul_relations = relationship("UserSoulRelation", back_populates="soul")


class UserSoulRelation(Base):
    __tablename__ = "user_soul_relations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    soul_id = Column(Integer, ForeignKey("souls.id"), nullable=False)
    intimacy = Column(Integer, default=0)
    possession = Column(Float, default=0.0)
    trial_count = Column(Integer, default=0)

    user = relationship("User", back_populates="user_soul_relations")
    soul = relationship("Soul", back_populates="user_soul_relations")
