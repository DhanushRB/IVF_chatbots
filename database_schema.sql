-- IVF Chatbot Database Schema
-- MySQL Database Schema for session management, file metadata, and query logging

CREATE DATABASE IF NOT EXISTS ivf_chatbot;
USE ivf_chatbot;

-- User Sessions Table
CREATE TABLE IF NOT EXISTS user_sessions (
    session_id VARCHAR(36) PRIMARY KEY,
    user_id INT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP DEFAULT (CURRENT_TIMESTAMP + INTERVAL 24 HOUR),
    is_active BOOLEAN DEFAULT TRUE,
    INDEX idx_session_active (is_active, expires_at)
);

-- Uploaded Files Metadata Table
CREATE TABLE IF NOT EXISTS uploaded_files (
    file_id VARCHAR(36) PRIMARY KEY,
    session_id VARCHAR(36) NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(512) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    row_count INT DEFAULT 0,
    column_count INT DEFAULT 0,
    columns_schema JSON DEFAULT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES user_sessions(session_id) ON DELETE CASCADE,
    INDEX idx_session_files (session_id),
    INDEX idx_upload_time (uploaded_at)
);

-- Query Logs Table
CREATE TABLE IF NOT EXISTS query_logs (
    query_id INT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(36) NOT NULL,
    file_id VARCHAR(36) NOT NULL,
    user_query TEXT NOT NULL,
    intent_detected VARCHAR(50) DEFAULT NULL,
    intent_confidence DECIMAL(3,2) DEFAULT NULL,
    pandas_code TEXT DEFAULT NULL,
    result_preview TEXT DEFAULT NULL,
    execution_time_ms INT DEFAULT NULL,
    success BOOLEAN DEFAULT FALSE,
    error_message TEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES user_sessions(session_id) ON DELETE CASCADE,
    FOREIGN KEY (file_id) REFERENCES uploaded_files(file_id) ON DELETE CASCADE,
    INDEX idx_session_queries (session_id, created_at),
    INDEX idx_file_queries (file_id),
    INDEX idx_success (success)
);

-- User Feedback Table
CREATE TABLE IF NOT EXISTS feedback (
    feedback_id INT AUTO_INCREMENT PRIMARY KEY,
    query_id INT NOT NULL,
    rating TINYINT CHECK (rating BETWEEN 1 AND 5),
    comment TEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (query_id) REFERENCES query_logs(query_id) ON DELETE CASCADE,
    INDEX idx_query_feedback (query_id)
);

-- Create a view for session statistics
CREATE OR REPLACE VIEW session_stats AS
SELECT 
    s.session_id,
    s.created_at,
    COUNT(DISTINCT f.file_id) as files_uploaded,
    COUNT(q.query_id) as total_queries,
    SUM(CASE WHEN q.success = TRUE THEN 1 ELSE 0 END) as successful_queries,
    AVG(q.execution_time_ms) as avg_execution_time_ms
FROM user_sessions s
LEFT JOIN uploaded_files f ON s.session_id = f.session_id
LEFT JOIN query_logs q ON s.session_id = q.session_id
GROUP BY s.session_id, s.created_at;
