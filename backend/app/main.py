from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import CORS_ORIGINS
from app.routes import potholes, roads, repairs, dashboard, confirmations, escalation

app = FastAPI(title="Nid de poule API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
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


@app.get("/health")
def health():
    return {"status": "ok"}
