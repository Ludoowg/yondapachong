from .database import Base
from sqlalchemy import Column, DateTime, Integer, String, Text, ForeignKey, func
from sqlalchemy.orm import relationship

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)

    username = Column(String(50), unique=True, nullable=False)

    email = Column(String(255), unique=True, nullable=False)

    password_hash = Column(String(255), nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Subreddits(Base): 
    __tablename__ = "subreddits"

    id = Column(Integer, primary_key=True)

    reddit_id = Column(String(255), unique=True, nullable=False)

    name = Column(String(255), unique=True, nullable=False)

    title = Column(Text, nullable=True)

    description = Column(Text, nullable=True)

    weekly_active_users = Column(Integer, nullable=True)

    weekly_contributions = Column(Integer, nullable=True)

    fetched_at = Column(DateTime(timezone=True), nullable=False)

    posts = relationship("Posts", back_populates="subreddit")


class Posts(Base): 
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True)

    reddit_id = Column(String(255), unique=True, nullable=False)

    subreddit_id =  Column(Integer, ForeignKey("subreddits.id"), nullable=False)

    author = Column(String(255), nullable=True)

    title = Column(Text, nullable=False)

    content = Column(Text, nullable=True)

    url = Column(Text, nullable=False)

    created_at = Column(DateTime(timezone=True), nullable=False)

    fetched_at = Column(DateTime(timezone=True), nullable=False)

    subreddit = relationship("Subreddits", back_populates="posts")

    comments = relationship("Comments", back_populates="post")


class Comments(Base): 
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True)

    reddit_id = Column(String(255), unique=True, nullable=False)

    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)

    author = Column(String(255), nullable=True)

    title = Column(Text, nullable=False)

    content = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), nullable=False)

    fetched_at = Column(DateTime(timezone=True), nullable=False)

    post = relationship("Posts", back_populates="comments")







