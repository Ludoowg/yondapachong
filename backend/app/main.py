from fastapi import FastAPI
from .routers import posts, user, auth, subreddits, comments


app = FastAPI()

app.include_router(user.router)
app.include_router(auth.router)
app.include_router(posts.router)
app.include_router(subreddits.router)
app.include_router(comments.router)









    
