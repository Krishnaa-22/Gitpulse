from fastapi import APIRouter,Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.models import ActivityModel
router=APIRouter(prefix="/api/activity",tags=["activity"])
@router.get("")
def activity(db:Session=Depends(get_db)):
    rows=db.query(ActivityModel).order_by(ActivityModel.created_at.desc()).limit(100).all()
    return [{"id":r.id,"kind":r.kind,"title":r.title,"target":r.target,"status":r.status,"details":r.details,"created_at":r.created_at} for r in rows]
