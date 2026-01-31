from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
import os
import shutil
from app.core.database import get_db
from app.core.config import settings
from app.core.security import generate_file_id, validate_uploaded_file, sanitize_filename
from app.models.models import UploadedFile
from app.schemas.schemas import FileUploadResponse
from app.agents.orchestrator import orchestrator

router = APIRouter(prefix="/api/upload", tags=["upload"])

@router.post("/", response_model=FileUploadResponse)
async def upload_csv(
    file: UploadFile = File(...),
    session_id: str = File(...),
    db: Session = Depends(get_db)
):
    """
    Upload a CSV or Excel file for analysis.
    
    Args:
        file: CSV or Excel file to upload
        session_id: Session identifier
        db: Database session
    
    Returns:
        File upload response with schema information
    """
    try:
        # Validate file
        file_size = 0
        content = await file.read()
        file_size = len(content)
        await file.seek(0)
        
        is_valid, error_msg = validate_uploaded_file(file.filename, file_size, settings.MAX_FILE_SIZE_MB)
        if not is_valid:
            raise HTTPException(status_code=400, detail=error_msg)
        
        # Generate file ID and sanitize filename
        file_id = generate_file_id()
        safe_filename = sanitize_filename(file.filename)
        
        # Save file to upload directory
        file_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}_{safe_filename}")
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Analyze file schema
        success, schema_info, error = orchestrator.analyze_file(file_path, file_id)
        
        if not success:
            # Clean up file
            os.remove(file_path)
            raise HTTPException(status_code=500, detail=f"Failed to analyze file: {error}")
        
        # Store file metadata in database
        file_metadata = UploadedFile(
            file_id=file_id,
            session_id=session_id,
            original_filename=file.filename,
            file_path=file_path,
            file_size_bytes=file_size,
            row_count=schema_info["row_count"],
            column_count=schema_info["column_count"],
            columns_schema=schema_info
        )
        
        db.add(file_metadata)
        db.commit()
        db.refresh(file_metadata)
        
        # Return response
        return FileUploadResponse(
            file_id=file_id,
            session_id=session_id,
            original_filename=file.filename,
            file_size_bytes=file_size,
            row_count=schema_info["row_count"],
            column_count=schema_info["column_count"],
            columns_schema=schema_info,
            preview=schema_info["preview"],
            message="File uploaded and analyzed successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload error: {str(e)}")

@router.delete("/{file_id}")
async def delete_file(file_id: str, db: Session = Depends(get_db)):
    """
    Delete an uploaded file.
    
    Args:
        file_id: File identifier
        db: Database session
    
    Returns:
        Success message
    """
    try:
        # Get file metadata
        file_metadata = db.query(UploadedFile).filter(UploadedFile.file_id == file_id).first()
        
        if not file_metadata:
            raise HTTPException(status_code=404, detail="File not found")
        
        # Delete physical file
        if os.path.exists(file_metadata.file_path):
            os.remove(file_metadata.file_path)
        
        # Delete from database
        db.delete(file_metadata)
        db.commit()
        
        # Clear from cache
        from app.services.pandas_service import pandas_service
        pandas_service.clear_cache(file_id)
        
        return {"message": "File deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Delete error: {str(e)}")
