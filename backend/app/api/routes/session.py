from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import generate_session_id
from app.models.models import UserSession
from app.schemas.schemas import SessionCreate, SessionResponse
from datetime import datetime, timedelta

router = APIRouter(prefix="/api/session", tags=["session"])

@router.post("/", response_model=SessionResponse)
async def create_session(
    request: SessionCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new user session.
    
    Args:
        request: Session creation request
        db: Database session
    
    Returns:
        Session information
    """
    try:
        session_id = generate_session_id()
        expires_at = datetime.now() + timedelta(hours=24)
        
        session = UserSession(
            session_id=session_id,
            user_id=request.user_id,
            expires_at=expires_at,
            is_active=True
        )
        
        db.add(session)
        db.commit()
        db.refresh(session)
        
        return SessionResponse(
            session_id=session.session_id,
            created_at=session.created_at,
            expires_at=session.expires_at,
            is_active=session.is_active
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Session creation error: {str(e)}")

@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str, db: Session = Depends(get_db)):
    """
    Get session information.
    
    Args:
        session_id: Session identifier
        db: Database session
    
    Returns:
        Session information
    """
    try:
        from app.models.models import UploadedFile
        
        session = db.query(UserSession).filter(UserSession.session_id == session_id).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Check if expired
        if datetime.now() > session.expires_at:
            session.is_active = False
            db.commit()
        
        # Get associated files and extract preview from schema
        db_files = db.query(UploadedFile).filter(UploadedFile.session_id == session_id).all()
        files = []
        for f in db_files:
            # Extract preview from columns_schema if available
            preview = []
            if f.columns_schema and "preview" in f.columns_schema:
                preview = f.columns_schema["preview"]
            
            files.append({
                "file_id": f.file_id,
                "session_id": f.session_id,
                "original_filename": f.original_filename,
                "file_size_bytes": f.file_size_bytes,
                "row_count": f.row_count,
                "column_count": f.column_count,
                "columns_schema": f.columns_schema,
                "preview": preview,
                "uploaded_at": f.uploaded_at
            })
        
        return SessionResponse(
            session_id=session.session_id,
            created_at=session.created_at,
            expires_at=session.expires_at,
            is_active=session.is_active,
            files=files
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Session retrieval error: {str(e)}")

@router.delete("/{session_id}")
async def delete_session(session_id: str, db: Session = Depends(get_db)):
    """
    Delete a session and all associated data.
    
    Args:
        session_id: Session identifier
        db: Database session
    
    Returns:
        Success message
    """
    try:
        session = db.query(UserSession).filter(UserSession.session_id == session_id).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Delete session (cascade will delete associated files and queries)
        db.delete(session)
        db.commit()
        
        # Clear cache
        from app.services.cache_service import cache_service
        cache_service.clear()
        
        return {"message": "Session deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Session deletion error: {str(e)}")
