import logging
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, interactions, movies, recommendations

_FORMAT = "%(asctime)s | %(name)-30s | %(levelname)-5s | %(message)s"
logging.basicConfig(level=logging.INFO, format=_FORMAT, datefmt="%H:%M:%S")
for name in ("cf", "services"):
    log = logging.getLogger(name)
    log.setLevel(logging.INFO)
    if not log.handlers:
        h = logging.StreamHandler(sys.stdout)
        h.setFormatter(logging.Formatter(_FORMAT))
        log.addHandler(h)
logging.getLogger("httpx").setLevel(logging.WARNING)

app = FastAPI(
    title="Movies Recommender API",
    description="""
    A collaborative-filtering-based movie recommendation engine. 
    
    ## Authentication Flow
    1. `POST /auth/register` — create an account (returns a JWT token)
    2. `POST /auth/login` — sign in (returns a JWT token)  
    3. Use the token as a `Bearer` header on all protected endpoints
    
    ## Core Workflow
    - Browse **trending** movies or **search** for specific titles
    - **Rate** movies (1-5) to train your taste profile
    - **Like** movies or add them to your **watchlist**
    - Once you've rated 5+ movies, hit `/recommendations/me` for CF-based picks
    - Fallback: popular movies (most-rated first) when you haven't rated enough yet
    
    ## Data Sources
    - **TMDB** — all movie metadata (poster, overview, genres, release date)
    - **MovieLens 25M** — seed ratings for collaborative filtering cold-start
    """,
    version="0.1.0",
    contact={"name": "Movies Recommender Team"},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(movies.router)
app.include_router(interactions.router)
app.include_router(recommendations.router)


@app.get("/", tags=["health"])
async def root():
    """Health check. Returns API status and a link to the interactive docs."""
    return {"message": "Movies Recommender API", "docs": "/docs"}
