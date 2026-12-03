from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from fastapi.staticfiles import StaticFiles

from app.core.config import CORS_ORIGINS
from app.core.uploads import UPLOAD_ROOT
from app.routers import (
    addresses,
    auth,
    customers,
    dashboard,
    favorites,
    foods,
    orders,
    reviews,
    uploads,
)
from app.routers import (
    activity,
    admin_categories,
    admin_reviews,
    admins,
    reports,
    riders,
)

app = FastAPI(title="TastyBite API")

app.add_middleware(
    CORSMiddleware,
    # Set CORS_ORIGINS in .env for production (see app/core/config.py).
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(foods.router)
app.include_router(orders.router)
app.include_router(dashboard.router)
app.include_router(addresses.router)
app.include_router(favorites.router)
app.include_router(reviews.router)
app.include_router(customers.router)
app.include_router(uploads.router)
app.include_router(admin_reviews.router)
app.include_router(admins.router)
app.include_router(admin_categories.router)
app.include_router(riders.router)
app.include_router(reports.router)
app.include_router(activity.router)


# Uploaded food photos, e.g. /uploads/foods/3f2a....jpg
UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_ROOT), name="uploads")


@app.get("/")
def root():
    return {"message": "TastyBite API is running"}