from fastapi import APIRouter
from app.core.progress import get_progress
router=APIRouter(prefix="/api/progress",tags=["progress"])
@router.get("/{task_id}")
def progress(task_id:str): return get_progress(task_id)
