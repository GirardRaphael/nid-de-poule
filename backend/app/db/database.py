from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "sqlite:///./nid_de_poule.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

Base = declarative_base()


def ensure_sqlite_schema() -> None:
    inspector = inspect(engine)
    pothole_columns = {column["name"] for column in inspector.get_columns("potholes")}

    if "confidence_score" not in pothole_columns:
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE potholes ADD COLUMN confidence_score FLOAT DEFAULT 50.0")
            )


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
