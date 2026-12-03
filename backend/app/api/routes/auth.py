from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
def login():
    raise HTTPException(501, "TODO(M2): JWT login")
