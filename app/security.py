import os
import uuid
import jwt
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.database import redis_client

SECRET_KEY = os.getenv("JWT_SECRET", "chiave_segreta_b_and_b_12345!")
ALGORITHM = "HS256"
security = HTTPBearer()

def create_access_token(data: dict, expires_delta: timedelta):
    """Creo la chiave veloce per aprire le porte. Vive solo 15 minuti."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + expires_delta
    # Aggiungo un ID univoco (jti) per riconoscere ogni singola chiave creata
    jti = str(uuid.uuid4()) 
    
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc), "jti": jti})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt, jti

def create_refresh_token(user_id: str, booking_id: str, expires_delta: timedelta):
    """Creo la chiave a lunga durata (fino al check-out) che serve a generare nuovi access token."""
    expire = datetime.now(timezone.utc) + expires_delta
    jti = str(uuid.uuid4())
    to_encode = {
        "sub": user_id,
        "booking_id": booking_id, # Lego la chiave alla prenotazione specifica!
        "type": "refresh",
        "exp": expire,
        "jti": jti
    }
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_jwt_and_permissions(room_id: str, credentials: HTTPAuthorizationCredentials = Security(security)):
    """Questo è il 'Lettore della porta'. Controlla la chiave senza usare il database lento."""
    token = credentials.credentials
    try:
        # Decodifico la chiave matematica
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        jti = payload.get("jti")
        allowed_rooms = payload.get("allowed_rooms", [])
        
        # Unica regola esterna: Controllo al volo se l'Host ha bloccato questa chiave su Redis
        if redis_client.exists(f"blacklist:{jti}"):
            raise HTTPException(status_code=401, detail="Chiave revocata dall'Host.")
            
        # Controllo se la chiave ha il permesso per QUESTA specifica porta
        if room_id not in allowed_rooms:
            raise HTTPException(status_code=403, detail="Non hai accesso a questa stanza.")
            
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Chiave scaduta naturalmente.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Chiave finta o manomessa.")