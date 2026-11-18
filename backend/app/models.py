from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)

    username = Column(String(50), unique=True, nullable=False)

    email = Column(String(255), unique=True, nullable=False)

    password_hash = Column(String(255), nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    searches = relationship("Search", back_populates="user")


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

    searches = relationship("Search", secondary="search_subreddits", back_populates="subreddits")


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

    searches = relationship("Search", secondary="search_posts", back_populates="posts")


class Comments(Base): 
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True)

    reddit_id = Column(String(255), unique=True, nullable=False)

    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)

    author = Column(String(255), nullable=True)

    title = Column(Text, nullable=False)

    content = Column(Text, nullable=True)

    url = Column(Text, nullable=False)

    created_at = Column(DateTime(timezone=True), nullable=False)

    fetched_at = Column(DateTime(timezone=True), nullable=False)

    post = relationship("Posts", back_populates="comments")

    searches = relationship("Search", secondary="search_comments", back_populates="comments")


class Search(Base):
    __tablename__ = "searches"
    __table_args__ = (
        Index(
            "uq_searches_one_pending_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'pending'"),
        ),
    )

    id = Column(Integer, primary_key=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    query = Column(String(255), nullable=False)

    response = Column(Text, nullable=True)

    sources = Column(JSONB, nullable=True)

    status = Column(String(20), nullable=False, default="pending", server_default="pending")

    error = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    deleted_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="searches")

    subreddits = relationship("Subreddits", secondary="search_subreddits", back_populates="searches")

    posts = relationship("Posts", secondary="search_posts", back_populates="searches")

    comments = relationship("Comments", secondary="search_comments", back_populates="searches")

    embedding = Column(Vector(384), nullable=True)

    

class SearchSubreddit(Base):
    __tablename__ = "search_subreddits"

    search_id = Column(Integer, ForeignKey("searches.id"), primary_key=True)

    subreddit_id = Column(Integer, ForeignKey("subreddits.id"), primary_key=True)


class SearchPost(Base):
    __tablename__ = "search_posts"

    search_id = Column(Integer, ForeignKey("searches.id"), primary_key=True)

    post_id = Column(Integer, ForeignKey("posts.id"), primary_key=True)


class SearchComment(Base):
    __tablename__ = "search_comments"

    search_id = Column(Integer, ForeignKey("searches.id"), primary_key=True)

    comment_id = Column(Integer, ForeignKey("comments.id"), primary_key=True)


class RagChunk(Base):
    __tablename__ = "rag_chunks"

    id = Column(Integer, primary_key=True)

    source_type = Column(String(20), nullable=False)

    post_id = Column(Integer, ForeignKey("posts.id"), nullable=True)

    comment_id = Column(Integer, ForeignKey("comments.id"), nullable=True)

    chunk_index = Column(Integer, nullable=False)

    text = Column(Text, nullable=False)

    start_char = Column(Integer, nullable=True)
    end_char = Column(Integer, nullable=True)

    embedding = Column(Vector(384), nullable=True)

 