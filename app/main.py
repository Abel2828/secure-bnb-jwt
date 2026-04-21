from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine
from app import models
from app.routers import auth, rooms

# Dico al sistema di creare le tabelle nel DB appena si accende
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="SecureB&B API", version="3.2")

# Permetto al mio file HTML (il frontend) di comunicare senza essere bloccato dal browser
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Collego le due strade del mio server (autenticazione e serrature)
app.include_router(auth.router, prefix="/api/auth")
app.include_router(rooms.router, prefix="/api/rooms")