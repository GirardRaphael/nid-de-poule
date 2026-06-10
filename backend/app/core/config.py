import os


def _csv_env(name: str, default: str) -> list[str]:
    return [value.strip() for value in os.getenv(name, default).split(",") if value.strip()]


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./nid_de_poule.db")
CORS_ORIGINS = _csv_env(
    "CORS_ORIGINS",
    "http://127.0.0.1:5500,http://localhost:5500,http://127.0.0.1:8080,http://localhost:8080",
)
