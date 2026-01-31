from typing import Dict, Any, Tuple, Optional
import pandas as pd
import numpy as np
from app.services.pandas_service import pandas_service
from app.services.gemini_service import gemini_service

class ValidationAgent:
    """
    Agent responsible for validating execution results and formatting responses.
    """
    
    def __init__(self):
        self.name = "ValidationAgent"
        self.supported_visualization_intents = ["visualization", "chart", "graph", "plot"]
    
    def validate_and_format(
        self,
        result: Any,
        intent: str,
        query: str,
        schema_info: Dict[str, Any]
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Validate execution result and format response.
        
        Args:
            result: Execution result
            intent: Detected intent
            query: Original user query
            schema_info: CSV schema information
        
        Returns:
            Tuple of (is_valid, formatted_response, error_message)
        """
        # Run validation checks
        is_valid, validation_error = self._validate_result(result, intent, schema_info)
        
        if not is_valid:
            return False, None, validation_error
        
        # Format the result
        formatted_response = self._format_response(result, intent, query)
        
        return True, formatted_response, None
    
    def _validate_result(
        self,
        result: Any,
        intent: str,
        schema_info: Dict[str, Any]
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate that result is correct and reasonable.
        
        Args:
            result: Execution result
            intent: Detected intent
            schema_info: CSV schema information
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check 1: Result is not None
        if result is None:
            return False, "Query returned no result"
        
        # Check 2: Type validation based on intent
        if intent == "count" and not isinstance(result, (int, np.integer)):
            return False, f"Count query should return an integer, got {type(result)}"
        
        if intent == "aggregation" and not isinstance(result, (int, float, np.number)):
            return False, f"Aggregation query should return a number, got {type(result)}"
        
        # Check 3: Range validation for counts
        if intent == "count" and isinstance(result, (int, np.integer)):
            max_rows = schema_info.get('row_count', 0)
            if result < 0 or result > max_rows:
                return False, f"Count result {result} is outside valid range [0, {max_rows}]"
        
        # Check 4: DataFrame validation
        if isinstance(result, pd.DataFrame):
            if result.empty:
                return False, "Query returned an empty result"
            
            # For visualization intent, allow DataFrames without column validation
            # Also allow for aggregation/filter intents that may use groupby (creates new columns)
            if intent not in self.supported_visualization_intents and intent not in ['aggregation', 'filter', 'group']:
                # Check if columns exist in schema (only for simple queries)
                schema_columns = [col['name'] for col in schema_info['columns']]
                for col in result.columns:
                    if col not in schema_columns:
                        # Allow numeric column names (from groupby operations)
                        if not isinstance(col, (int, float, np.integer, np.floating)):
                            return False, f"Result contains unknown column: {col}"
        
        # Check 5: Series validation
        if isinstance(result, pd.Series):
            if result.empty:
                return False, "Query returned an empty result"
        
        # Check 6: Numeric range validation
        if isinstance(result, (int, float, np.number)):
            if np.isnan(result) or np.isinf(result):
                return False, "Result is NaN or Infinity"
        
        # Check 7: Visualization data validation
        if intent in self.supported_visualization_intents:
            if not isinstance(result, (pd.DataFrame, pd.Series, dict, list)):
                return False, "Visualization query should return DataFrame, Series, dict, or list"
        
        return True, None
    
    def _format_response(self, result: Any, intent: str, query: str) -> str:
        """
        Format result into human-readable response.
        
        Args:
            result: Execution result
            intent: Detected intent
            query: Original user query
        
        Returns:
            Formatted response string
        """
        # Use Gemini to format natural language response
        try:
            formatted = gemini_service.format_response(query, result, intent)
            return formatted
        except:
            # Fallback to simple formatting
            return self._simple_format(result, intent)
    
    def _simple_format(self, result: Any, intent: str) -> str:
        """
        Simple fallback formatting without LLM.
        
        Args:
            result: Execution result
            intent: Detected intent
        
        Returns:
            Formatted string
        """
        if isinstance(result, (int, np.integer)):
            return f"The result is: {result}"
        
        if isinstance(result, (float, np.floating)):
            return f"The result is: {result:.2f}"
        
        if isinstance(result, str):
            return result
        
        if isinstance(result, pd.DataFrame):
            # Check if this is visualization data
            if len(result) <= 50:  # Reasonable size for visualization
                return f"Here are the results (suitable for visualization):\n\n{pandas_service.format_result(result)}"
            return f"Here are the results:\n\n{pandas_service.format_result(result)}"
        
        if isinstance(result, pd.Series):
            return f"Here are the results:\n\n{pandas_service.format_result(result)}"
        
        if isinstance(result, dict):
            # Format dictionary results (common for visualization data)
            formatted_items = [f"{k}: {v}" for k, v in result.items()]
            return "Results:\n" + "\n".join(formatted_items[:20])  # Limit to 20 items
        
        if isinstance(result, (list, tuple)):
            if len(result) <= 20:
                return f"The results are: {', '.join(str(x) for x in result)}"
            return f"The results are: {', '.join(str(x) for x in result[:20])}... ({len(result)} total items)"
        
        return str(result)
    
    def add_metadata(self, response: str, confidence: float, execution_time_ms: int) -> Dict[str, Any]:
        """
        Add metadata to response.
        
        Args:
            response: Formatted response
            confidence: Confidence score
            execution_time_ms: Execution time in milliseconds
        
        Returns:
            Response with metadata
        """
        return {
            "answer": response,
            "confidence": confidence,
            "execution_time_ms": execution_time_ms,
            "data_source": "uploaded_csv"
        }

# Create global instance
validation_agent = ValidationAgent()
