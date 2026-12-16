import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_NAME = os.getenv("DB_NAME", "fotodb")
    DB_USER = os.getenv("DB_USER", "fotodb")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "fotodbpassword")
    MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY", "")
    PHOTO_SOURCE_DIR = os.getenv("PHOTO_SOURCE_DIR", "")
    THUMBNAIL_DIR = os.getenv("THUMBNAIL_DIR", "./thumbnails")
    THUMBNAIL_SIZE = int(os.getenv("THUMBNAIL_SIZE", "256"))
    DESCRIPTION_MODEL = os.getenv("DESCRIPTION_MODEL", "pixtral-12b-2409")
