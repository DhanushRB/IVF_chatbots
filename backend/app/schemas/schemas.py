from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

# File Upload Schemas
class FileUploadResponse(BaseModel):
    file_id: str
    session_id: str
    original_filename: str
    file_size_bytes: int
    row_count: int
    column_count: int
    columns_schema: Dict[str, Any]
    preview: List[Dict[str, Any]]
    message: str

# Schema Information
class ColumnInfo(BaseModel):
    name: str
    dtype: str
    nullable: bool
    unique_count: int
    sample_values: List[Any]

class SchemaInfo(BaseModel):
    columns: List[ColumnInfo]
    row_count: int
    memory_size_mb: float
    date_columns: List[str]
    numeric_columns: List[str]
    categorical_columns: List[str]
    preview: List[Dict[str, Any]]

# Intent Detection Schemas
class IntentResult(BaseModel):
    intent: str
    entities: Dict[str, Any]
    confidence: float
    clarification_needed: bool
    clarification_message: Optional[str] = None

# Code Generation Schemas
class CodeGenerationResult(BaseModel):
    pandas_code: str
    explanation: str
    confidence: float
    variables_used: List[str]
    columns_accessed: List[str]

# Query Execution Schemas
class ExecutionResult(BaseModel):
    success: bool
    result: Any
    error_message: Optional[str] = None
    execution_time_ms: int

# Chat Schemas
class ChatRequest(BaseModel):
    session_id: str
    file_id: str
    query: str
    context: Optional[List[Dict[str, str]]] = []

class ChatResponse(BaseModel):
    query_id: int
    answer: str
    intent: str
    confidence: float
    pandas_code: Optional[str] = None
    execution_time_ms: int
    suggestions: Optional[List[str]] = []
    clarification_needed: bool = False
    clarification_message: Optional[str] = None

# Session Schemas
class SessionCreate(BaseModel):
    user_id: Optional[int] = None

class FileInfo(BaseModel):
    file_id: str
    session_id: str
    original_filename: str
    file_size_bytes: int
    row_count: int
    column_count: int
    columns_schema: Optional[Dict[str, Any]] = None
    preview: List[Dict[str, Any]] = []
    uploaded_at: datetime

    class Config:
        from_attributes = True

class SessionResponse(BaseModel):
    session_id: str
    created_at: datetime
    expires_at: datetime
    is_active: bool
    files: List[FileInfo] = []

# Query History Schemas
class QueryHistoryItem(BaseModel):
    query_id: int
    user_query: str
    intent_detected: Optional[str]
    success: bool
    created_at: datetime

class QueryHistoryResponse(BaseModel):
    session_id: str
    queries: List[QueryHistoryItem]
    total_count: int

# Feedback Schemas
class FeedbackCreate(BaseModel):
    query_id: int
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None

class FeedbackResponse(BaseModel):
    feedback_id: int
    query_id: int
    rating: int
    comment: Optional[str]
    created_at: datetime

# Query Suggestions Schema
class QuerySuggestionsResponse(BaseModel):
    file_id: str
    suggestions: List[str]
