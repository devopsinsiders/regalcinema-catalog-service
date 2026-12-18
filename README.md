# 🎞️ RegalCinema Catalog Service

Movie and showtime catalog microservice for the **RegalCinema** 🎬 vintage singleplex platform. Built with **FastAPI** and **PostgreSQL**.

## 🏗️ Architecture & Responsibilities

- 🍿 Serves active movie listings and detailed movie metadata (`catalog` schema)
- 🕒 Exposes scheduled showtimes and pricing tiers for the single-screen auditorium
- 🩺 Read-only public catalog endpoints with healthcheck support

## 📡 API Endpoints

| Method | Path | Description | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Service metadata & theatre identifier | Public |
| `GET` | `/api/catalog/health` | Service health status | Public |
| `GET` | `/api/catalog/movies` | List all movies | Public |
| `GET` | `/api/catalog/movies/{movie_id}` | Get movie details by ID | Public |
| `GET` | `/api/catalog/showtimes` | List scheduled showtimes | Public |
| `GET` | `/api/catalog/showtimes/{showtime_id}` | Get showtime details by ID | Public |

## ⚙️ Environment Variables

| Variable | Description | Default |
| :--- | :--- | :--- |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://regalcinema_user:regalcinema_password@postgres:5432/regal_cinema` |

## 🚀 Running Locally & with Docker

### 🐳 Docker
```bash
docker build -t regalcinema-catalog-service .
docker run -p 8002:8002 \
  -e DATABASE_URL="postgresql://regalcinema_user:regalcinema_password@postgres:5432/regal_cinema" \
  regalcinema-catalog-service
```

### 💻 Local Development
```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload
```
