"""
Seed script: loads MovieLens 25M dataset into the database.

Expects files in app/seed/:
  movies.csv   (movieId,title,genres)
  links.csv    (movieId,imdbId,tmdbId)
  ratings.csv  (userId,movieId,rating,timestamp)

Usage:
  python -m app.seed.seed
"""

import math
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import select

from app.db.session import async_session
from app.models.interaction import Interaction
from app.models.movie import Movie
from app.models.user import User

SEED_DIR = Path(__file__).resolve().parent
BATCH_SIZE = 5000


async def seed():
    movies_path = SEED_DIR / "movies.csv"
    links_path = SEED_DIR / "links.csv"
    ratings_path = SEED_DIR / "ratings.csv"

    if not movies_path.exists() or not ratings_path.exists():
        print(f"MovieLens files not found in {SEED_DIR}")
        print("Expected: movies.csv, links.csv, ratings.csv")
        return

    async with async_session() as db:
        # ── Step 1: Load and merge movies + links ──────────────────────
        print("[1/4] Loading and merging movies.csv + links.csv ...")
        movies_df = pd.read_csv(movies_path)
        links_df = pd.read_csv(links_path)

        merged = movies_df.merge(links_df, on="movieId", how="inner")
        before = len(merged)
        merged = merged.dropna(subset=["tmdbId"])
        print(f"  Movies with tmdbId: {len(merged):,} (dropped {before - len(merged):,} with missing tmdbId)")

        merged["tmdbId"] = merged["tmdbId"].astype(int)

        before_dedup = len(merged)
        merged = merged.drop_duplicates(subset="tmdbId")
        n_dup = before_dedup - len(merged)
        if n_dup:
            print(f"  Dropped {n_dup:,} duplicate tmdbId rows")
        print(f"  Total movies to process: {len(merged):,}")

        # ── Step 2: Insert movies ──────────────────────────────────────
        print("[2/4] Inserting movies into database ...")

        existing_result = await db.execute(
            select(Movie.movielens_id, Movie.tmdb_id).where(Movie.is_seed == True)
        )
        existing_seed_rows = existing_result.all()
        existing_movielens = {r[0] for r in existing_seed_rows if r[0] is not None}
        existing_tmdb = {r[1] for r in existing_seed_rows if r[1] is not None}

        if existing_movielens:
            print(f"  Found {len(existing_movielens):,} already-seeded movies, will skip duplicates")

        movie_id_map = {}
        movie_insert_count = 0
        new_movies_batch = []
        total_to_insert = len(merged)
        last_pct = -1

        for idx, (_, row) in enumerate(merged.iterrows()):
            ml_id = int(row["movieId"])
            tmdb = int(row["tmdbId"])
            if ml_id in existing_movielens or tmdb in existing_tmdb:
                continue

            new_movies_batch.append(Movie(
                tmdb_id=tmdb,
                movielens_id=ml_id,
                title=row["title"],
                genres=row["genres"],
                is_seed=True,
            ))
            movie_insert_count += 1

            if len(new_movies_batch) >= BATCH_SIZE:
                db.add_all(new_movies_batch)
                await db.flush()
                new_movies_batch.clear()
                pct = int(idx / total_to_insert * 100)
                if pct != last_pct:
                    print(f"  Movies progress: {pct:>3}% ({idx:,} / {total_to_insert:,})")
                    last_pct = pct

        if new_movies_batch:
            db.add_all(new_movies_batch)
            await db.flush()

        if movie_insert_count:
            await db.commit()
            print(f"  Movies progress: 100% ({total_to_insert:,} / {total_to_insert:,})")

        new_movies = await db.execute(
            select(Movie).where(Movie.is_seed == True)
        )
        for m in new_movies.scalars().all():
            movie_id_map[m.movielens_id] = m.id

        if existing_movielens:
            prev_movies = await db.execute(
                select(Movie).where(Movie.movielens_id.in_(existing_movielens))
            )
            for m in prev_movies.scalars().all():
                movie_id_map[m.movielens_id] = m.id

        print(f"  Total movies in map: {len(movie_id_map):,} (inserted {movie_insert_count:,} new)")

        # ── Step 3: Create seed users ──────────────────────────────────
        print("[3/4] Creating ghost users ...")
        print("  Reading unique userIds from ratings.csv ...")
        user_ids = pd.read_csv(ratings_path, usecols=["userId"])["userId"].unique()
        total_users = len(user_ids)
        print(f"  Total unique MovieLens users: {total_users:,}")

        existing_seed_users = await db.execute(
            select(User.id).where(User.is_seed == True).order_by(User.id)
        )
        existing_seed_ids = existing_seed_users.scalars().all()

        user_id_map = {}
        user_insert_count = 0

        if existing_seed_ids:
            sorted_user_ids = sorted(user_ids)
            for i, db_id in enumerate(existing_seed_ids):
                if i < len(sorted_user_ids):
                    user_id_map[sorted_user_ids[i]] = db_id
            print(f"  Found {len(existing_seed_ids):,} existing seed users, skipped insert")
        else:
            sorted_user_ids = sorted(user_ids)
            print(f"  Inserting {total_users:,} ghost users ...")
            user_batch = []
            user_last_pct = -1

            for ui_idx, ml_user_id in enumerate(sorted_user_ids):
                user_batch.append(User(
                    email=None,
                    hashed_password=None,
                    is_seed=True,
                ))
                user_insert_count += 1

                if len(user_batch) >= BATCH_SIZE:
                    db.add_all(user_batch)
                    await db.flush()
                    user_batch.clear()
                    pct = int(ui_idx / total_users * 100)
                    if pct != user_last_pct:
                        print(f"  Users progress: {pct:>3}% ({ui_idx:,} / {total_users:,})")
                        user_last_pct = pct

            if user_batch:
                db.add_all(user_batch)
                await db.flush()

            if user_insert_count:
                await db.commit()
                print(f"  Users progress: 100% ({total_users:,} / {total_users:,})")

            new_users = await db.execute(
                select(User.id).where(User.is_seed == True).order_by(User.id)
            )
            new_ids = new_users.scalars().all()
            for ml_uid, db_uid in zip(sorted_user_ids, new_ids):
                user_id_map[int(ml_uid)] = db_uid

            print(f"  Inserted {user_insert_count:,} ghost users")

        # ── Step 4: Insert interactions (chunked) ──────────────────────
        print("[4/4] Inserting ratings in chunks of 100K ...")

        # Count total rating rows without loading the file
        print("  Counting total ratings ...")
        total_ratings = 0
        with open(ratings_path) as f:
            next(f)  # skip header
            for _ in f:
                total_ratings += 1
        print(f"  Total ratings to process: {total_ratings:,}")

        chunks = pd.read_csv(
            ratings_path,
            chunksize=100000,
            dtype={"userId": int, "movieId": int, "rating": float, "timestamp": int},
        )

        total_inserted = 0
        total_skipped = 0
        rows_processed = 0
        last_pct = -1

        for chunk in chunks:
            batch_interactions = []
            for _, row in chunk.iterrows():
                db_user_id = user_id_map.get(int(row["userId"]))
                db_movie_id = movie_id_map.get(int(row["movieId"]))
                if db_user_id is None or db_movie_id is None:
                    total_skipped += 1
                    continue

                batch_interactions.append(Interaction(
                    user_id=db_user_id,
                    movie_id=db_movie_id,
                    interaction_type="rating",
                    rating_value=float(row["rating"]),
                    created_at=datetime.fromtimestamp(int(row["timestamp"])),
                ))

            db.add_all(batch_interactions)
            await db.flush()
            await db.commit()

            total_inserted += len(batch_interactions)
            rows_processed += len(chunk)
            pct = int(rows_processed / total_ratings * 100)
            if pct != last_pct:
                print(f"  Ratings progress: {pct:>3}% ({rows_processed:>12,} / {total_ratings:,}) | inserted={total_inserted:,} skipped={total_skipped:,}")
                last_pct = pct

        # ── Step 5: Summary ────────────────────────────────────────────
        print()
        print("═" * 50)
        print("             SEEDING COMPLETE")
        print("═" * 50)
        print(f"  Movies in DB:        {len(movie_id_map):>12,}")
        print(f"  Users in DB:         {len(user_id_map):>12,}")
        print(f"  Ratings inserted:    {total_inserted:>12,}")
        print(f"  Ratings skipped:     {total_skipped:>12,}")
        print("─" * 50)
        print(f"  Total processed:     {total_inserted + total_skipped:>12,}")
        print("═" * 50)


async def reset_seed():
    async with async_session() as db:
        from sqlalchemy import text

        await db.execute(
            text(
                "DELETE FROM interactions WHERE user_id IN (SELECT id FROM users WHERE is_seed = TRUE)"
            )
        )
        await db.execute(text("DELETE FROM users WHERE is_seed = TRUE"))
        await db.execute(text("DELETE FROM movies WHERE is_seed = TRUE"))
        await db.commit()
        print("Seed data reset complete.")


if __name__ == "__main__":
    import asyncio

    asyncio.run(seed())
