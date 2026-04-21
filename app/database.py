import os
import redis
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

# Carico le password dal file .env
load_dotenv()

# Preparo il "motore" per parlare con PostgreSQL
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Questa funzione mi permette di aprire e chiudere la comunicazione col DB in modo sicuro
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Collego anche Redis, la mia memoria RAM per le emergenze
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_client = redis.from_url(REDIS_URL, decode_responses=True)