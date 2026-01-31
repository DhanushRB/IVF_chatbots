from sqlalchemy import Column, String, Integer, Boolean, TIMESTAMP, ForeignKey, Text, BigInteger, DECIMAL, JSON, text
from sqlalchemy.sql import func
from app.core.database import Base

class UserSession(Base):
    __tablename__ = "user_sessions"
    
    session_id = Column(String(36), primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
    expires_at = Column(TIMESTAMP, server_default=func.date_add(func.current_timestamp(), text("INTERVAL 24 HOUR")))
    is_active = Column(Boolean, default=True, index=True)

class UploadedFile(Base):
    __tablename__ = "uploaded_files"
    
    file_id = Column(String(36), primary_key=True, index=True)
    session_id = Column(String(36), ForeignKey("user_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_size_bytes = Column(BigInteger, nullable=False)
    row_count = Column(Integer, default=0)
    column_count = Column(Integer, default=0)
    columns_schema = Column(JSON, nullable=True)
    uploaded_at = Column(TIMESTAMP, server_default=func.current_timestamp(), index=True)

class QueryLog(Base):
    __tablename__ = "query_logs"
    
    query_id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("user_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True)
    file_id = Column(String(36), ForeignKey("uploaded_files.file_id", ondelete="CASCADE"), nullable=False, index=True)
    user_query = Column(Text, nullable=False)
    intent_detected = Column(String(50), nullable=True)
    intent_confidence = Column(DECIMAL(3, 2), nullable=True)
    pandas_code = Column(Text, nullable=True)
    result_preview = Column(Text, nullable=True)
    execution_time_ms = Column(Integer, nullable=True)
    success = Column(Boolean, default=False, index=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp(), index=True)

class Feedback(Base):
    __tablename__ = "feedback"
    
    feedback_id = Column(Integer, primary_key=True, autoincrement=True)
    query_id = Column(Integer, ForeignKey("query_logs.query_id", ondelete="CASCADE"), nullable=False, index=True)
    rating = Column(Integer, nullable=True)  # 1-5
    comment = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
