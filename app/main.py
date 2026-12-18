import os
from contextlib import contextmanager
from datetime import date

import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://regalcinema_user:regalcinema_password@postgres:5432/regal_cinema")

app = FastAPI(title="RegalCinema Catalog Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@contextmanager
def get_db():
    conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
    try:
        yield conn
    finally:
        conn.close()


def serialize_showtime(row: dict) -> dict:
    item = dict(row)
    if item.get("show_date"):
        item["show_date"] = item["show_date"].isoformat()
    if item.get("show_time"):
        item["show_time"] = item["show_time"].strftime("%H:%M")
    return item


def serialize_movie(row: dict) -> dict:
    item = dict(row)
    if item.get("rating") is not None:
        item["rating"] = float(item["rating"])
    if item.get("release_date"):
        item["release_date"] = item["release_date"].isoformat()
    return item


@app.get("/")
def root():
    return {
        "theatre": "RegalCinema",
        "service": "catalog-service",
        "status": "ok",
        "health": "/api/catalog/health",
        "docs": "/docs",
    }


@app.get("/api/catalog/health")
def health():
    return {"status": "ok", "service": "catalog-service"}


@app.get("/api/catalog/movies")
def list_movies(status: str | None = Query(default=None)):
    with get_db() as conn:
        with conn.cursor() as cur:
            if status:
                cur.execute(
                    "SELECT * FROM catalog.movies WHERE status = %s ORDER BY id",
                    (status.upper(),),
                )
            else:
                cur.execute("SELECT * FROM catalog.movies ORDER BY status DESC, id")
            movies = [serialize_movie(r) for r in cur.fetchall()]

            # Attach upcoming showtimes for each movie
            cur.execute(
                """
                SELECT id, movie_id, show_date, show_time, format, language
                FROM catalog.showtimes
                WHERE is_active = TRUE AND show_date >= CURRENT_DATE
                ORDER BY show_date, show_time
                """
            )
            showtimes_by_movie: dict[int, list] = {}
            for st in cur.fetchall():
                showtimes_by_movie.setdefault(st["movie_id"], []).append(serialize_showtime(st))

            for m in movies:
                m["showtimes"] = showtimes_by_movie.get(m["id"], [])
    return {"movies": movies}


@app.get("/api/catalog/movies/{movie_id}")
def get_movie(movie_id: int):
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM catalog.movies WHERE id = %s", (movie_id,))
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Movie not found")
            movie = serialize_movie(row)

            cur.execute(
                """
                SELECT id, movie_id, show_date, show_time, format, language
                FROM catalog.showtimes
                WHERE movie_id = %s AND is_active = TRUE AND show_date >= CURRENT_DATE
                ORDER BY show_date, show_time
                """,
                (movie_id,),
            )
            movie["showtimes"] = [serialize_showtime(r) for r in cur.fetchall()]
    return movie


@app.get("/api/catalog/showtimes")
def list_showtimes(show_date: date | None = Query(default=None), movie_id: int | None = Query(default=None)):
    query = """
        SELECT s.id, s.movie_id, s.show_date, s.show_time, s.format, s.language,
               m.title AS movie_title, m.poster_url, m.duration_minutes, m.certification, m.genre
        FROM catalog.showtimes s
        JOIN catalog.movies m ON m.id = s.movie_id
        WHERE s.is_active = TRUE AND s.show_date >= CURRENT_DATE
    """
    params = []
    if show_date:
        query += " AND s.show_date = %s"
        params.append(show_date)
    if movie_id:
        query += " AND s.movie_id = %s"
        params.append(movie_id)
    query += " ORDER BY s.show_date, s.show_time"

    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(query, tuple(params))
            rows = [serialize_showtime(r) for r in cur.fetchall()]
    return {"showtimes": rows}


@app.get("/api/catalog/showtimes/{showtime_id}")
def get_showtime_detail(showtime_id: int):
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT s.id, s.movie_id, s.show_date, s.show_time, s.format, s.language,
                       m.title AS movie_title, m.poster_url, m.duration_minutes, m.certification, m.genre
                FROM catalog.showtimes s
                JOIN catalog.movies m ON m.id = s.movie_id
                WHERE s.id = %s AND s.is_active = TRUE
                """,
                (showtime_id,),
            )
            showtime = cur.fetchone()
            if not showtime:
                raise HTTPException(status_code=404, detail="Showtime not found")

            cur.execute(
                """
                SELECT id, row_label, seat_number, seat_label, tier, price_inr::float AS price_inr, wing, row_order, col_order
                FROM catalog.seats
                ORDER BY row_order, col_order
                """
            )
            seats = [dict(r) for r in cur.fetchall()]

    return {
        "showtime": serialize_showtime(showtime),
        "tiers": [
            {"tier": "SILVER", "label": "Silver (Stall)", "rows": "A – C", "price_inr": 80},
            {"tier": "GOLD", "label": "Gold (Dress Circle)", "rows": "D – G", "price_inr": 120},
            {"tier": "PLATINUM", "label": "Platinum (Balcony)", "rows": "H – J", "price_inr": 160},
        ],
        "seats": seats,
    }
