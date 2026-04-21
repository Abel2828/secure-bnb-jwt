import uuid
import enum
from datetime import datetime
from sqlalchemy import Column, String, Enum, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.database import Base

# Creo due categorie di utenti per fare ordine
class UserRole(enum.Enum):
    HOST = "host"
    GUEST = "guest"

# Creo gli stati della prenotazione (In attesa o Approvata)
class BookingStatus(enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"

# Tabella degli Utenti. Uso un ID strano (UUID) generato a caso per sicurezza.
class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.GUEST, nullable=False)
    bookings = relationship("Booking", back_populates="guest")

# Tabella delle Prenotazioni. È la parte più importante per evitare l'overbooking.
class Booking(Base):
    __tablename__ = "bookings"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    guest_id = Column(String, ForeignKey("users.id"), nullable=False)
    room_id = Column(String, nullable=False)
    check_in = Column(DateTime, nullable=False)
    check_out = Column(DateTime, nullable=False)
    status = Column(Enum(BookingStatus), default=BookingStatus.PENDING, nullable=False)
    guest = relationship("User", back_populates="bookings")

# Tabella dei Refresh Token. Li salvo qui per poterli "bruciare" se qualcuno li ruba.
class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    token = Column(String, primary_key=True, index=True)
    guest_id = Column(String, ForeignKey("users.id"), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    # Questo interruttore mi dice se la chiave è stata disattivata
    is_revoked = Column(Boolean, default=False)