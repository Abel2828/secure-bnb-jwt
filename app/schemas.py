from pydantic import BaseModel, EmailStr
from datetime import datetime

# Quando un cliente prenota, mi aspetto questi dati esatti:
class BookingCreateRequest(BaseModel):
    email: EmailStr
    room_id: str
    check_in: datetime
    check_out: datetime

# L'host per approvare mi manda solo l'ID
class ApproveBookingRequest(BaseModel):
    booking_id: str

# Questa è la risposta che mando al telefono del cliente (le due chiavi)
class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    jti: str
    message: str

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class RevokeRequest(BaseModel):
    jti: str
    time_to_live_seconds: int
    room_id: str