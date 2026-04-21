from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
from app import schemas, security, database, models

router = APIRouter()

@router.post("/book-room")
def request_booking(request: schemas.BookingCreateRequest, db: Session = Depends(database.get_db)):
    """Ho creato questa funzione per ricevere le prenotazioni ed evitare l'overbooking."""
    # Tolgo i fusi orari per fare controlli precisi
    check_in = request.check_in.replace(tzinfo=None)
    check_out = request.check_out.replace(tzinfo=None)
    now = datetime.now()

    # Blocco chi cerca di prenotare nel passato o con date impossibili
    if check_in < (now - timedelta(minutes=5)):
        raise HTTPException(status_code=400, detail="Il Check-in non può essere nel passato.")
    if check_out <= check_in:
        raise HTTPException(status_code=400, detail="Il Check-out deve essere dopo il Check-in.")

    # Cerco nel database se c'è già una prenotazione attiva che si accavalla con queste date
    overlap_query = db.query(models.Booking).filter(
        models.Booking.room_id == request.room_id,
        models.Booking.status.in_([models.BookingStatus.APPROVED, models.BookingStatus.PENDING]),
        models.Booking.check_out > now, # Ignoro vecchie prenotazioni passate
        models.Booking.check_in < check_out,
        models.Booking.check_out > check_in
    ).first()

    # Se c'è un accavallamento, blocco tutto subito
    if overlap_query:
        raise HTTPException(status_code=400, detail="Questa stanza è già occupata nelle date richieste.")

    # Registro l'utente e lo salvo nel database
    user = db.query(models.User).filter(models.User.email == request.email).first()
    if not user:
        user = models.User(email=request.email, hashed_password="password_finta", role=models.UserRole.GUEST)
        db.add(user)
        db.commit()
        db.refresh(user)

    # Creo la prenotazione "In Attesa"
    new_booking = models.Booking(guest_id=user.id, room_id=request.room_id, check_in=check_in, check_out=check_out, status=models.BookingStatus.PENDING)
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)

    return {"status": "success", "booking_id": new_booking.id}


@router.post("/approve-booking", response_model=schemas.TokenResponse)
def approve_and_generate_key(request: schemas.ApproveBookingRequest, db: Session = Depends(database.get_db)):
    """Qui l'Host approva, e io genero le chiavi digitali (JWT)."""
    booking = db.query(models.Booking).filter(models.Booking.id == request.booking_id).first()
    if not booking or booking.status != models.BookingStatus.PENDING:
        raise HTTPException(status_code=400, detail="Prenotazione non valida.")

    # Calcolo quanto manca al check-out per capire quanto deve durare il Token
    now = datetime.now()
    time_to_checkout = booking.check_out - now
    if time_to_checkout.total_seconds() <= 0:
        booking.status = models.BookingStatus.REJECTED
        db.commit()
        raise HTTPException(status_code=400, detail="Impossibile approvare: la data è già passata.")

    booking.status = models.BookingStatus.APPROVED
    db.commit()

    # Creo le due chiavi: una veloce (15 min) e una lenta (fino al check-out)
    token_data = {"sub": booking.guest.email, "role": booking.guest.role.value, "allowed_rooms": [booking.room_id]}
    access_token, jti = security.create_access_token(token_data, timedelta(minutes=15))
    refresh_token = security.create_refresh_token(booking.guest_id, booking.id, time_to_checkout)

    # Salvo la chiave lunga su database per poterla bloccare se necessario
    db_refresh = models.RefreshToken(token=refresh_token, guest_id=booking.guest_id, expires_at=booking.check_out)
    db.add(db_refresh)
    db.commit()

    return {"access_token": access_token, "refresh_token": refresh_token, "jti": jti, "message": "Chiavi generate."}


@router.post("/refresh", response_model=schemas.TokenResponse)
def refresh_access_token(request: schemas.RefreshTokenRequest, db: Session = Depends(database.get_db)):
    """Qui l'app del telefono mi chiede chiavi nuove quando i 15 minuti scadono (Token Rotation)."""
    try:
        # Leggo la vecchia chiave per capire di chi si tratta
        payload = security.jwt.decode(request.refresh_token, security.SECRET_KEY, algorithms=[security.ALGORITHM])
        if payload.get("type") != "refresh": raise HTTPException(status_code=401, detail="Questo non è un refresh token.")
        booking_id = payload.get("booking_id")
    except security.jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token falso o rovinato.")

    # Controllo che questo vecchio token non sia già stato bruciato in passato (Sicurezza!)
    db_token = db.query(models.RefreshToken).filter(models.RefreshToken.token == request.refresh_token).first()
    if not db_token or db_token.is_revoked:
        raise HTTPException(status_code=401, detail="Token già usato. Sicurezza compromessa.")

    booking = db.query(models.Booking).filter(models.Booking.id == booking_id, models.Booking.status == models.BookingStatus.APPROVED).first()
    if not booking: raise HTTPException(status_code=403, detail="Prenotazione non trovata.")

    # BRUCIO la vecchia chiave nel database (Token Rotation)
    db_token.is_revoked = True
    
    now = datetime.now()
    time_to_checkout = booking.check_out - now
    if time_to_checkout.total_seconds() <= 0: raise HTTPException(status_code=401, detail="Tempo scaduto.")
    
    # Genero e salvo le nuove chiavi fresche
    new_access, new_jti = security.create_access_token({"sub": booking.guest.email, "allowed_rooms": [booking.room_id]}, timedelta(minutes=15))
    new_refresh = security.create_refresh_token(booking.guest_id, booking.id, time_to_checkout)

    new_db_token = models.RefreshToken(token=new_refresh, guest_id=booking.guest_id, expires_at=booking.check_out)
    db.add(new_db_token)
    db.commit()

    return {"access_token": new_access, "refresh_token": new_refresh, "jti": new_jti, "message": "Chiavi rinnovate."}


@router.post("/revoke-key")
def revoke_digital_key(request: schemas.RevokeRequest, db: Session = Depends(database.get_db)):
    """Bottone rosso di emergenza: blocca la chiave e libera la stanza."""
    # Metto l'ID della chiave nella memoria Redis (effetto istantaneo)
    database.redis_client.setex(f"blacklist:{request.jti}", request.time_to_live_seconds, "revoked")
    
    # Se è una revoca vera (e non solo una rotazione di sicurezza), libero la stanza per gli altri clienti
    if request.room_id and request.room_id != "ROTATION":
        now = datetime.now()
        active_booking = db.query(models.Booking).filter(
            models.Booking.room_id == request.room_id,
            models.Booking.status == models.BookingStatus.APPROVED,
            models.Booking.check_out > now
        ).first()

        if active_booking:
            # "Taglio" la prenotazione in questo momento
            active_booking.check_out = now
            db.commit()

    return {"message": "Accesso revocato."}


@router.delete("/reset-system")
def reset_system(db: Session = Depends(database.get_db)):
    """Pulisco completamente i database. Utile per ripartire da zero durante i test."""
    db.query(models.RefreshToken).delete()
    db.query(models.Booking).delete()
    db.query(models.User).delete()
    db.commit()
    database.redis_client.flushdb()
    return {"message": "Sistema formattato."}