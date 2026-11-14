from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field



class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    id : int
    username: str
    email: EmailStr
    model_config = ConfigDict(from_attributes=True)


class UserLogin(BaseModel):
    email: EmailStr
    password: str 


class Subreddit(BaseModel):
    reddit_id: str
    name: str
    title: Optional[str] = None
    description: Optional[str] = None
    weekly_active_users: Optional[int] = None
    weekly_contributions: Optional[int] = None
    fetched_at: datetime


class SubredditOut(BaseModel):
    id: int
    search_id: Optional[int] = None
    reddit_id: str
    name: str
    title: Optional[str] = None
    description: Optional[str] = None
    weekly_active_users: Optional[int] = None
    weekly_contributions: Optional[int] = None
    fetched_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Post(BaseModel):
    reddit_id: str
    subreddit_id: int
    author: Optional[str] = None
    title: str
    content: Optional[str] = None
    url: str
    created_at: datetime
    fetched_at: datetime

class PostOut(BaseModel):
    id: int
    search_id: Optional[int] = None
    reddit_id: str
    subreddit_id: int
    author: Optional[str] = None
    title: str
    content: Optional[str] = None
    url: str
    created_at: datetime
    fetched_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Comment(BaseModel):
    reddit_id: str
    post_id: int
    author: Optional[str] = None
    title: str
    content: Optional[str] = None
    url: str
    created_at: datetime
    fetched_at: datetime

class CommentOut(BaseModel):
    id: int
    search_id: Optional[int] = None
    reddit_id: str
    post_id: int
    author: Optional[str] = None
    title: str
    content: Optional[str] = None
    url: str
    created_at: datetime
    fetched_at: datetime
    model_config = ConfigDict(from_attributes=True)


class Source(BaseModel):
    source_id: int
    rag_id: int
    post_id: int | None = None
    comment_id: int | None = None
    url: str | None = None


class SearchListItem(BaseModel):
    id: int
    query: str
    status: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class Search(BaseModel):
    id: int
    user_id: int
    query: str
    status: str
    response: str | None = None
    sources: list[Source] | None = None
    error: str | None = None
    created_at: datetime
    subreddits: list[SubredditOut] = []
    posts: list[PostOut] = []
    comments: list[CommentOut] = []
    model_config = ConfigDict(from_attributes=True)

class SearchCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    query: str = Field(min_length=3, max_length=255)


class SearchAccepted(BaseModel):
    id: int
    status: str


class RagChunk(BaseModel):
    id: int
    source_type: str
    post_id: Optional[int]
    comment_id: Optional[int]
    chunk_index: int
    text: str
    start_char: Optional[int]
    end_char: Optional[int]

class Token(BaseModel):
    access_token: str
    token_type: str
    

class SearchResult(BaseModel):
        query: str
        response: str
        sources: list[Source]


class LLMSearchResult(BaseModel):
    query: str
    response: str
    source_ids: list[int]