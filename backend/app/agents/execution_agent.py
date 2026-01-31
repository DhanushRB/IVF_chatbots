from typing import Dict, Any, Tuple, Optional
import time
from app.services.pandas_service import pandas_service
from app.core.security import execute_pandas_code_safely
from app.core.config import settings

class ExecutionAgent:
    """
    Agent responsible for executing Pandas code in a sandboxed environment.
    """
    
    def __init__(self):
        self.name = "ExecutionAgent"
    
    def execute(
        self,
        file_id: str,
        pandas_code: str
    ) -> Tuple[bool, Optional[Any], Optional[str], int]:
        """
        Execute Pandas code on the DataFrame with enhanced safety and monitoring.
        
        Args:
            file_id: File identifier
            pandas_code: Pandas code to execute
        
        Returns:
            Tuple of (success, result, error_message, execution_time_ms)
        """
        start_time = time.time()
        
        # Get DataFrame from cache
        df = pandas_service.get_dataframe(file_id)
        if df is None:
            return False, None, "DataFrame not found in cache", 0
        
        # Log execution attempt
        print(f"[ExecutionAgent] Executing code for file_id: {file_id}")
        print(f"[ExecutionAgent] Code: {pandas_code[:100]}...")  # Log first 100 chars
        
        try:
            # Get initial memory usage
            import psutil
            import os as os_module
            process = psutil.Process(os_module.getpid())
            initial_memory_mb = process.memory_info().rss / (1024 * 1024)
            
            # Execute code safely with timeout
            success, result, error = execute_pandas_code_safely(
                pandas_code,
                df,
                timeout=settings.CODE_EXECUTION_TIMEOUT
            )
            
            execution_time_ms = int((time.time() - start_time) * 1000)
            
            # Check memory usage after execution
            final_memory_mb = process.memory_info().rss / (1024 * 1024)
            memory_increase_mb = final_memory_mb - initial_memory_mb
            
            # Log memory usage
            print(f"[ExecutionAgent] Memory increase: {memory_increase_mb:.2f} MB")
            print(f"[ExecutionAgent] Execution time: {execution_time_ms} ms")
            
            # Warn if memory usage is high
            if memory_increase_mb > 100:  # More than 100MB increase
                print(f"[ExecutionAgent] WARNING: High memory usage detected")
            
            if not success:
                # Enhance error message
                enhanced_error = self._enhance_error_message(error, pandas_code)
                return False, None, enhanced_error, execution_time_ms
            
            print(f"[ExecutionAgent] Execution successful, result type: {type(result)}")
            return True, result, None, execution_time_ms
            
        except Exception as e:
            execution_time_ms = int((time.time() - start_time) * 1000)
            error_msg = f"Execution error: {str(e)}"
            print(f"[ExecutionAgent] {error_msg}")
            return False, None, error_msg, execution_time_ms
    
    def _enhance_error_message(self, error: str, code: str) -> str:
        """
        Enhance error messages to be more user-friendly.
        
        Args:
            error: Original error message
            code: Code that caused the error
        
        Returns:
            Enhanced error message
        """
        # Common error patterns and their user-friendly messages
        if "KeyError" in error:
            return "Column not found in the dataset. Please check the column name."
        elif "not supported between instances" in error:
            # Type mismatch error (e.g., comparing datetime with int)
            return "Data type mismatch detected. The column may contain dates instead of numbers, or vice versa. Please rephrase your query or specify the correct column."
        elif "TypeError" in error:
            return "Data type mismatch. The operation cannot be performed on this data type."
        elif "ValueError" in error:
            return "Invalid value encountered. Please check your data."
        elif "AttributeError" in error:
            return "Invalid operation attempted on the data."
        elif "timeout" in error.lower():
            return "Query execution timed out. Try simplifying your query."
        elif "memory" in error.lower():
            return "Query requires too much memory. Try filtering the data first."
        else:
            return error
    
    def execute_with_retry(
        self,
        file_id: str,
        pandas_code: str,
        max_retries: int = 2
    ) -> Tuple[bool, Optional[Any], Optional[str], int]:
        """
        Execute code with retry logic.
        
        Args:
            file_id: File identifier
            pandas_code: Pandas code to execute
            max_retries: Maximum number of retries
        
        Returns:
            Tuple of (success, result, error_message, execution_time_ms)
        """
        for attempt in range(max_retries + 1):
            success, result, error, exec_time = self.execute(file_id, pandas_code)
            
            if success:
                return True, result, None, exec_time
            
            # Don't retry on validation errors
            if error and "validation" in error.lower():
                return False, None, error, exec_time
        
        return False, None, f"Failed after {max_retries + 1} attempts", exec_time

# Create global instance
execution_agent = ExecutionAgent()
