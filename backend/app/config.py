from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/movies_recommender"
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    TMDB_API_KEY: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    @property
    def async_database_url(self) -> str:
        url = self.DATABASE_URL
        if url.startswith("postgresql+asyncpg://"):
            return url
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)

        parsed = urlparse(url)
        qs = parse_qs(parsed.query, keep_blank_values=True)
        for key in list(qs.keys()):
            if key in ("sslmode", "channel_binding"):
                qs.pop(key)
        new_query = urlencode(qs, doseq=True) if qs else ""
        return urlunparse(parsed._replace(query=new_query))

    @property
    def async_connect_args(self) -> dict:
        parsed = urlparse(self.DATABASE_URL)
        qs = parse_qs(parsed.query, keep_blank_values=True)
        args = {}
        sslmode = qs.get("sslmode", [None])[0]
        if sslmode:
            args["ssl"] = sslmode
        return args


settings = Settings()
