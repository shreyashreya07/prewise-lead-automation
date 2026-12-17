
from fastapi import FastAPI

from app.config import APP_NAME
from app.database.connection import engine, Base
from app.database import models

from app.api.instagram import router as instagram_router
from app.api.website import router as website_router
from app.api.leads import router as leads_router
from app.api.followups import router as followups_router
from app.api.opt_out import router as opt_out_router
from app.api.bookings import router as bookings_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title=APP_NAME)

app.include_router(instagram_router)
app.include_router(website_router)
app.include_router(leads_router)
app.include_router(followups_router)
app.include_router(opt_out_router)
app.include_router(bookings_router)


@app.get("/")
def home():
    return {
        "message": "Prewise Lead Automation is running!",
        "status": "success"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "database": "configured"
    }
