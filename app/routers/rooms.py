from fastapi import APIRouter, Depends
from app import security

router = APIRouter()

@router.post("/{room_id}/unlock")
def unlock_room(room_id: str, token_payload: dict = Depends(security.verify_jwt_and_permissions)):
    """
    Se l'utente arriva fin qui, significa che il mio "guardiano" (security.verify_jwt_and_permissions) 
    ha controllato la crittografia, la scadenza e Redis e ha detto "Ok, puoi passare".
    """
    guest_id = token_payload.get("sub")
    return {"status": "success", "message": f"Serratura {room_id} aperta per {guest_id}."}