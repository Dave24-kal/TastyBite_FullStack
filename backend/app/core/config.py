import os

from dotenv import load_dotenv


load_dotenv()


DATABASE_URL = os.getenv("DATABASE_URL")


JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)

# Email configuration
SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL")
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "TastyBite")
APP_URL = os.getenv("APP_URL", "http://localhost:8080")


if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not configured.")

if not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is not configured.")

# Comma-separated origins allowed to call the API from a browser, e.g.
# "https://tastybite.com,https://admin.tastybite.com". "*" (the default)
# allows any origin: fine for development, too open for production.
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "*").split(",")
    if origin.strip()
]

# The restaurant's time zone: "today" for sold-out meals and the days in
# sales reports follow this clock, not the server's.
RESTAURANT_TIMEZONE = os.getenv("RESTAURANT_TIMEZONE", "Africa/Addis_Ababa")

# Google sign-in: comma-separated OAuth client IDs whose ID tokens we accept.
# Use the *Web* client ID (Android sends it as serverClientId, so its tokens
# carry that audience too).
GOOGLE_CLIENT_IDS = [
    client_id.strip()
    for client_id in os.getenv("GOOGLE_CLIENT_IDS", "").split(",")
    if client_id.strip()
]
