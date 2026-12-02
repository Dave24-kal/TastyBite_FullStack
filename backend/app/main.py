from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from fastapi.staticfiles import StaticFiles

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

app = FastAPI(title="TastyBite API")

app.add_middleware(
    CORSMiddleware,
    # DEVELOPMENT: Allow all origins for testing
    # PRODUCTION: Restrict to specific domains:
    # allow_origins=[
    #     "http://localhost:8080",      # Flutter web dev
    #     "http://localhost:5173",      # React admin dev
    #     "https://yourdomain.com",     # Production frontend
    #     "https://admin.yourdomain.com"  # Production admin
    # ],
    allow_origins=["*"],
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

# Uploaded food photos, e.g. /uploads/foods/3f2a....jpg
UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_ROOT), name="uploads")


@app.get("/")
def root():
    return {"message": "TastyBite API is running"}