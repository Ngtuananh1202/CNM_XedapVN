from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db_name = db.execute(text("SELECT current_database()")).scalar_one()
        return {"status": "ok", "database": "connected", "db_name": db_name}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database error: {exc}") from exc