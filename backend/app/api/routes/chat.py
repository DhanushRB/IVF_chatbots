from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.models import QueryLog
from app.schemas.schemas import ChatRequest, ChatResponse, QuerySuggestionsResponse
from app.agents.orchestrator import orchestrator

router = APIRouter(prefix="/api/chat", tags=["chat"])

@router.post("/", response_model=ChatResponse)
async def process_query(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Process user query and return answer.
    
    Args:
        request: Chat request with query and file_id
        db: Database session
    
    Returns:
        Chat response with answer and metadata
    """
    try:
        # Process query through agent pipeline
        result = orchestrator.process_query(
            query=request.query,
            file_id=request.file_id,
            session_id=request.session_id,
            db=db,
            context=request.context
        )
        
        # Log query to database
        query_log = QueryLog(
            session_id=request.session_id,
            file_id=request.file_id,
            user_query=request.query,
            intent_detected=result.get("intent"),
            intent_confidence=result.get("confidence"),
            pandas_code=result.get("pandas_code"),
            result_preview=str(result.get("answer", ""))[:500],  # Truncate for storage
            execution_time_ms=result.get("execution_time_ms"),
            success=result.get("success", False),
            error_message=result.get("error")
        )
        
        db.add(query_log)
        db.commit()
        db.refresh(query_log)
        
        # Check if clarification is needed
        if result.get("clarification_needed"):
            return ChatResponse(
                query_id=query_log.query_id,
                answer=result.get("clarification_message", "Could you please clarify?"),
                intent="unknown",
                confidence=0.0,
                execution_time_ms=0,
                clarification_needed=True,
                clarification_message=result.get("clarification_message")
            )
        
        # Check for errors
        if not result.get("success"):
            raise HTTPException(
                status_code=500,
                detail=result.get("error", "Query processing failed")
            )
        
        # Return successful response
        return ChatResponse(
            query_id=query_log.query_id,
            answer=result["answer"],
            intent=result["intent"],
            confidence=result["confidence"],
            pandas_code=result.get("pandas_code"),
            execution_time_ms=result["execution_time_ms"],
            suggestions=result.get("suggestions", [])
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query processing error: {str(e)}")

@router.get("/suggestions/{file_id}", response_model=QuerySuggestionsResponse)
async def get_query_suggestions(file_id: str, db: Session = Depends(get_db)):
    """
    Get query suggestions for a file.
    
    Args:
        file_id: File identifier
    
    Returns:
        List of suggested queries
    """
    try:
        suggestions = orchestrator.get_query_suggestions(file_id, db)
        
        return QuerySuggestionsResponse(
            file_id=file_id,
            suggestions=suggestions
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating suggestions: {str(e)}")
