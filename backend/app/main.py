from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db.database import Base, engine
from app.routes import potholes, roads, repairs, dashboard, confirmations, escalation

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Nid de poule API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(potholes.router)
app.include_router(roads.router)
app.include_router(repairs.router)
app.include_router(dashboard.router)
app.include_router(confirmations.router)
app.include_router(escalation.router)


@app.get("/")
def root():
    return {"message": "Nid de poule backend is running"}