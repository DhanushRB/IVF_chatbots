from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.models import QueryLog, Feedback
from app.schemas.schemas import QueryHistoryResponse, QueryHistoryItem, FeedbackCreate, FeedbackResponse

router = APIRouter(prefix="/api/history", tags=["history"])

@router.get("/{session_id}", response_model=QueryHistoryResponse)
async def get_query_history(
    session_id: str,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    Get query history for a session.
    
    Args:
        session_id: Session identifier
        limit: Maximum number of queries to return
        db: Database session
    
    Returns:
        Query history
    """
    try:
        queries = db.query(QueryLog).filter(
            QueryLog.session_id == session_id
        ).order_by(
            QueryLog.created_at.desc()
        ).limit(limit).all()
        
        history_items = [
            QueryHistoryItem(
                query_id=q.query_id,
                user_query=q.user_query,
                intent_detected=q.intent_detected,
                success=q.success,
                created_at=q.created_at
            )
            for q in queries
        ]
        
        return QueryHistoryResponse(
            session_id=session_id,
            queries=history_items,
            total_count=len(history_items)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving history: {str(e)}")

@router.post("/feedback", response_model=FeedbackResponse)
async def submit_feedback(
    feedback: FeedbackCreate,
    db: Session = Depends(get_db)
):
    """
    Submit feedback for a query.
    
    Args:
        feedback: Feedback data
        db: Database session
    
    Returns:
        Feedback confirmation
    """
    try:
        # Verify query exists
        query = db.query(QueryLog).filter(QueryLog.query_id == feedback.query_id).first()
        if not query:
            raise HTTPException(status_code=404, detail="Query not found")
        
        # Create feedback
        feedback_entry = Feedback(
            query_id=feedback.query_id,
            rating=feedback.rating,
            comment=feedback.comment
        )
        
        db.add(feedback_entry)
        db.commit()
        db.refresh(feedback_entry)
        
        return FeedbackResponse(
            feedback_id=feedback_entry.feedback_id,
            query_id=feedback_entry.query_id,
            rating=feedback_entry.rating,
            comment=feedback_entry.comment,
            created_at=feedback_entry.created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error submitting feedback: {str(e)}")
