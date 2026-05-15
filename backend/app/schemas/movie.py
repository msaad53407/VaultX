from pydantic import BaseModel, Field


class MovieResponse(BaseModel):
    """Detailed movie object returned by the API."""

    id: int = Field(description="Internal database ID for this movie.")
    tmdb_id: int | None = Field(description="TMDB (The Movie Database) ID. Used for fetching posters and metadata from TMDB.")
    title: str = Field(description="Movie title, typically includes release year in parentheses (e.g. 'Toy Story (1995)').")
    genres: str | None = Field(description="Pipe-separated genre list (e.g. 'Adventure|Animation|Children|Comedy').")
    overview: str | None = Field(description="Short plot synopsis.")
    poster_url: str | None = Field(description="Full URL to the movie poster image (TMDB w500 size).")
    release_date: str | None = Field(description="Release date in YYYY-MM-DD format.")
    vote_average: float | None = Field(description="TMDB average vote score (0-10 scale).")
    
    is_watchlist: bool | None = Field(default=False, description="Whether the current user has added this to their watchlist.")
    is_liked: bool | None = Field(default=False, description="Whether the current user has liked this movie.")
    user_rating: float | None = Field(default=None, description="The current user's rating for this movie, if any.")

    model_config = {"from_attributes": True}


class MovieListResponse(BaseModel):
    """Paginated list of movies."""

    results: list[MovieResponse] = Field(description="Array of movie objects for the current page.")
    total: int = Field(description="Total number of results across all pages (for TMDB-backed endpoints, this is the TMDB total).")
    page: int = Field(description="Current page number (1-indexed).", ge=1)
