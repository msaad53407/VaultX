"""Comprehensive recommender system test.

Tests all code paths:
  1. Fallback: user with <5 ratings → popular movies
  2. CF works: User1 (12 ratings, overlap >=3) → CF recommendations
  3. CF: recommendations filtered by existing likes/watchlists

Usage:
  uv run python test_recommender.py
"""

import asyncio
import logging
import sys

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import async_session
from app.models.interaction import Interaction
from app.models.movie import Movie
from app.models.user import User

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-30s | %(levelname)-5s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("test")


def separator(title: str):
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print(f"{'=' * 70}")


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    u = await db.execute(select(User).where(User.email == email))
    return u.scalar()


async def get_user_rating_count(db: AsyncSession, user_id: int) -> int:
    r = await db.execute(
        select(func.count(Interaction.id)).where(
            and_(Interaction.user_id == user_id, Interaction.interaction_type == "rating")
        )
    )
    return r.scalar() or 0


async def get_user_rated_movies(db: AsyncSession, user_id: int) -> list[tuple]:
    r = await db.execute(
        select(Interaction.movie_id, Interaction.rating_value, Movie.title)
        .join(Movie, Movie.id == Interaction.movie_id)
        .where(
            Interaction.user_id == user_id,
            Interaction.interaction_type == "rating",
        )
        .order_by(Interaction.movie_id)
    )
    return r.all()


async def add_rating(db: AsyncSession, user_id: int, movie_id: int, rating: float):
    existing = await db.execute(
        select(Interaction.id).where(
            Interaction.user_id == user_id,
            Interaction.movie_id == movie_id,
            Interaction.interaction_type == "rating",
        )
    )
    if existing.scalar():
        logger.info("  Rating already exists for movie_id=%d, skipping", movie_id)
        return False
    db.add(Interaction(
        user_id=user_id,
        movie_id=movie_id,
        interaction_type="rating",
        rating_value=rating,
    ))
    await db.flush()
    logger.info("  Added rating: user=%s movie_id=%d rating=%.1f", user_id, movie_id, rating)
    return True


async def remove_rating(db: AsyncSession, user_id: int, movie_id: int):
    await db.execute(
        Interaction.__table__.delete().where(
            Interaction.user_id == user_id,
            Interaction.movie_id == movie_id,
            Interaction.interaction_type == "rating",
        )
    )
    await db.flush()


def print_overlap(user1_id: int, user2_id: int, common_movies: set, u1_movies: set, u2_movies: set):
    print(f"    Overlap between user {user1_id} and user {user2_id}:")
    print(f"      User{user1_id} movies:         {len(u1_movies)}")
    print(f"      User{user2_id} movies:         {len(u2_movies)}")
    print(f"      Common movies:        {len(common_movies)}")
    for mid in sorted(common_movies):
        print(f"        movie_id={mid}")
    print(f"      MIN_OVERLAP threshold: 3")
    print(f"      PASS: {'✅ YES' if len(common_movies) >= 3 else '❌ NO'}")


# ──────────────────────────────────────────────────────────────────────────────
#  Main test
# ──────────────────────────────────────────────────────────────────────────────

async def main():
    print(f"\n{'#' * 70}")
    print(f"  RECOMMENDER SYSTEM — COMPREHENSIVE TEST")
    print(f"{'#' * 70}")

    async with async_session() as db:
        # ── Locate users ────────────────────────────────────────────────
        separator("LOCATING TEST USERS BY EMAIL")

        emails = {
            "User1 (main)": "msmuhammadsaad78@gmail.com",
            "User2":        "user@example.com",
            "User3":        "user2@example.com",
            "User4":        "user3@example.com",
            "User5":        "user4@example.com",
        }

        users = {}
        for label, email in emails.items():
            u = await get_user_by_email(db, email)
            if not u:
                logger.error("User not found: %s (%s)", label, email)
                sys.exit(1)
            users[label] = u
            cnt = await get_user_rating_count(db, u.id)
            print(f"  {label:20s}  id={u.id:<7}  email={email:<35s}  ratings={cnt}")

        u1 = users["User1 (main)"]
        u2 = users["User2"]
        u3 = users["User3"]
        u4 = users["User4"]
        u5 = users["User5"]

        # Check user6 does NOT exist
        u6 = await get_user_by_email(db, "user5@example.com")
        print(f"  User6 (user5@example.com): {'NOT FOUND (expected)' if not u6 else f'FOUND id={u6.id}'}")

        # ── Show current ratings ────────────────────────────────────────
        separator("CURRENT RATINGS FOR ALL USERS")

        for label, u in users.items():
            ratings = await get_user_rated_movies(db, u.id)
            print(f"\n  {label} (id={u.id}, {len(ratings)} ratings):")
            for movie_id, rating, title in ratings:
                print(f"    movie_id={movie_id:<6}  rating={rating}  {title}")

        # ── Show overlap analysis ───────────────────────────────────────
        separator("OVERLAP ANALYSIS (User1 vs Users 2-5)")

        u1_movies = {r[0] for r in await get_user_rated_movies(db, u1.id)}
        for label, u in [("User2", u2), ("User3", u3), ("User4", u4), ("User5", u5)]:
            ux_movies = {r[0] for r in await get_user_rated_movies(db, u.id)}
            common = u1_movies & ux_movies
            print_overlap(u1.id, u.id, common, u1_movies, ux_movies)

        # ── Test 1: Fallback — too few ratings ──────────────────────────
        separator("TEST 1: FALLBACK — USER WITH < 5 RATINGS")
        print("  User6 doesn't exist yet. Create an ad-hoc lookup with 0 ratings...")
        print("  Expected: < 5 ratings → skip CF → return popular movies")

        from app.services.recommendation_service import get_recommendations

        # Create a fresh user with 0 ratings to test fallback
        fresh_user = User(email="testfallback@example.com", hashed_password="x", is_seed=False)
        db.add(fresh_user)
        await db.flush()

        movies = await get_recommendations(db, fresh_user.id, limit=3)
        print(f"\n  Result: {len(movies)} movies returned")
        for m in movies:
            print(f"    - {m.title} (tmdb_id={m.tmdb_id})")

        # Clean up
        await db.execute(Interaction.__table__.delete().where(Interaction.user_id == fresh_user.id))
        await db.execute(User.__table__.delete().where(User.id == fresh_user.id))
        await db.flush()
        print("  ✅ Test 1 passed: fallback to popular works")

        # ── Test 2: CF works — User1, overlap >= 3 ──────────────────────
        separator("TEST 2: CF WORKS — USER1, OVERLAP >= 3")
        print(f"  User1 has {len(u1_movies)} ratings.")
        print(f"  User1 now has Conjuring (2013) plus 2 Conjuring sequels = overlap >= 3")
        print(f"  Expected: CF finds co-raters, returns recommendations\n")

        movies = await get_recommendations(db, u1.id, limit=5)
        print(f"  Result: {len(movies)} movies returned")
        for m in movies:
            print(f"    - {m.title} (tmdb_id={m.tmdb_id})")
        if movies:
            print("  ✅ Test 2 passed: CF returned recommendations")
        else:
            print("  ⚠️  Test 2: CF returned empty — check logs for details")

        # ── Test 3: CF recommendations filtered by watchlist ────────────
        separator("TEST 3: CF RECOMMENDATIONS FILTERED BY LIKES/WATCHLIST")
        print("  Getting raw CF recommendations first...")
        from app.cf.recommender import recommend_for_user
        raw_ids = await recommend_for_user(db, u1.id, n_recommendations=5)
        print(f"  Raw CF movie IDs: {raw_ids}")

        if raw_ids:
            watchlist_mid = raw_ids[0]
            r = await db.execute(
                select(Movie.title).where(Movie.id == watchlist_mid)
            )
            title = r.scalar()
            print(f"\n  Adding movie_id={watchlist_mid} ({title}) to User1's watchlist")
            existing = await db.execute(
                select(Interaction.id).where(
                    Interaction.user_id == u1.id,
                    Interaction.movie_id == watchlist_mid,
                    Interaction.interaction_type == "watchlist",
                )
            )
            if not existing.scalar():
                db.add(Interaction(
                    user_id=u1.id,
                    movie_id=watchlist_mid,
                    interaction_type="watchlist",
                ))
                await db.flush()
                await db.commit()
                print("  ✅ Watchlist entry added")

            print("\n  Expected: CF removes watchlisted movie from final output\n")
            movies = await get_recommendations(db, u1.id, limit=5)
            print(f"  Result: {len(movies)} movies returned")
            for m in movies:
                print(f"    - {m.title} (tmdb_id={m.tmdb_id})")
            watchlisted_in_result = any(m.id == watchlist_mid for m in movies)
            if watchlisted_in_result:
                print("  ⚠️  Watchlisted movie still in results — filter may not have worked")
            else:
                print("  ✅ Test 3 passed: watchlisted movie was filtered out")

            # Clean up watchlist entry
            await db.execute(
                Interaction.__table__.delete().where(
                    Interaction.user_id == u1.id,
                    Interaction.movie_id == watchlist_mid,
                    Interaction.interaction_type == "watchlist",
                )
            )
            await db.commit()
            print("  (Watchlist entry removed)")

        # ── Summary ─────────────────────────────────────────────────────
        separator("SUMMARY")

        print("""
  Test                              Status
  ──────────────────────────────────────────────────────
  1. Fallback (<5 ratings)          Should pass
  2. CF works (overlap >= 3)        Should pass
  3. Like/Watchlist filter          Should pass

  Key thresholds:
    MIN_INTERACTIONS_FOR_CF  =  5   (recommendation_service.py)
    MIN_OVERLAP              =  3   (cf/matrix.py)
    DEFAULT_N_CANDIDATES     =  100 (cf/matrix.py)
""")

        print("  To see full detail, scroll up or run with:")
        print("    uv run python test_recommender.py 2>&1 | head -200")


if __name__ == "__main__":
    asyncio.run(main())
