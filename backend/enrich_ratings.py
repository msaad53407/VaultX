"""Enrich Users 2-5 with more ratings to improve CF accuracy.

Adds:
  - Common movies with User1 → increases overlap for better similarity
  - New movies User1 hasn't rated → creates recommendations to discover
"""

import asyncio
from sqlalchemy import select
from app.db.session import async_session
from app.models.user import User
from app.models.interaction import Interaction
from app.models.movie import Movie

# ── Mapping ──────────────────────────────────────────────────────────────────
USER_EMAILS = {
    "User2": "user@example.com",
    "User3": "user2@example.com",
    "User4": "user3@example.com",
    "User5": "user4@example.com",
}

# Movies that User1 HAS rated → add to Users 2-5 to increase overlap
# (movie_id, rating, title)
OVERLAP_MOVIES = [
    (315,  5.0, "The Shawshank Redemption"),
    (352,  4.0, "Forrest Gump"),
    (62284, 5.0, "They Will Kill You"),
    (62288, 5.0, "Project Hail Mary"),
    (62290, 4.0, "The Super Mario Galaxy Movie"),
]

# Movies that User1 has NOT rated → added to Users 2-5 for recommendations
NEW_MOVIES = [
    (293,   5.0, "Pulp Fiction"),
    (586,   5.0, "The Silence of the Lambs"),
    (2464,  5.0, "The Matrix"),
    (523,   5.0, "Schindler's List"),
    (1220,  5.0, "Inception"),
    (258,   5.0, "Star Wars"),
    (476,   5.0, "Jurassic Park"),
    (109,   4.0, "Braveheart"),
    (2849,  4.0, "Fight Club"),
    (837,   5.0, "The Godfather"),
]

ALL_MOVIES = OVERLAP_MOVIES + NEW_MOVIES


async def enrich():
    async with async_session() as db:
        # Verify all movie IDs exist
        all_ids = [m[0] for m in ALL_MOVIES]
        existing = await db.execute(select(Movie.id, Movie.title).where(Movie.id.in_(all_ids)))
        existing_map = {r[0]: r[1] for r in existing.all()}
        for mid, _, title in ALL_MOVIES:
            if mid not in existing_map:
                print(f"  ⚠️  Movie {mid} ({title}) not found in DB, skipping")
        valid_movie_ids = set(existing_map.keys())
        print(f"  Verified {len(valid_movie_ids)} / {len(ALL_MOVIES)} movies exist in DB")

        total_added = 0
        total_skipped = 0

        for label, email in USER_EMAILS.items():
            u = await db.execute(select(User).where(User.email == email))
            u = u.scalar()
            if not u:
                print(f"  ⚠️  {label} ({email}) not found, skipping")
                continue

            # Get existing ratings for this user
            existing_ratings = await db.execute(
                select(Interaction.movie_id)
                .where(
                    Interaction.user_id == u.id,
                    Interaction.interaction_type == "rating",
                )
            )
            already_rated = {r[0] for r in existing_ratings.all()}

            user_added = 0
            user_skipped = 0

            for mid, rating, title in ALL_MOVIES:
                if mid not in valid_movie_ids:
                    continue
                if mid in already_rated:
                    user_skipped += 1
                    continue

                db.add(Interaction(
                    user_id=u.id,
                    movie_id=mid,
                    interaction_type="rating",
                    rating_value=rating,
                ))
                user_added += 1

            await db.flush()
            print(f"  {label:8s} (id={u.id}): +{user_added} new, {user_skipped} already rated")
            total_added += user_added
            total_skipped += user_skipped

        await db.commit()
        print(f"\n  ✅ Done: {total_added} ratings added, {total_skipped} skipped")
        print()

        # Show summary
        for label, email in USER_EMAILS.items():
            u = await db.execute(select(User).where(User.email == email))
            u = u.scalar()
            cnt = await db.execute(
                select(Interaction.id)
                .where(
                    Interaction.user_id == u.id,
                    Interaction.interaction_type == "rating",
                )
            )
            n = len(cnt.all())
            print(f"  {label:8s}: now has {n} ratings")


async def show_overlap():
    """Display overlap between User1 and each test user."""
    async with async_session() as db:
        u1 = await db.execute(select(User).where(User.email == "msmuhammadsaad78@gmail.com"))
        u1 = u1.scalar()
        u1_rated = await db.execute(
            select(Interaction.movie_id, Movie.title)
            .join(Movie, Movie.id == Interaction.movie_id)
            .where(Interaction.user_id == u1.id, Interaction.interaction_type == "rating")
        )
        u1_movies = {r[0]: r[1] for r in u1_rated.all()}

        print(f"\n  User1 has {len(u1_movies)} ratings\n")

        for label, email in USER_EMAILS.items():
            u = await db.execute(select(User).where(User.email == email))
            u = u.scalar()
            ux_rated = await db.execute(
                select(Interaction.movie_id, Movie.title)
                .join(Movie, Movie.id == Interaction.movie_id)
                .where(Interaction.user_id == u.id, Interaction.interaction_type == "rating")
            )
            ux_movies = {r[0]: r[1] for r in ux_rated.all()}
            common = {mid: u1_movies[mid] for mid in u1_movies if mid in ux_movies}
            print(f"  {label:8s}: {len(ux_movies)} ratings, {len(common)} overlap with User1")


if __name__ == "__main__":
    print("=" * 60)
    print("  Enriching test user ratings for better CF")
    print("=" * 60)
    asyncio.run(enrich())
    print("\n" + "=" * 60)
    print("  Overlap analysis after enrichment")
    print("=" * 60)
    asyncio.run(show_overlap())
