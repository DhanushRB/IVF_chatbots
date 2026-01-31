from typing import Dict, Any, Tuple, Optional
from app.services.gemini_service import gemini_service
from app.core.security import validate_pandas_code

class CodeGenerationAgent:
    """
    Agent responsible for generating safe Pandas code based on intent and schema.
    """
    
    def __init__(self):
        self.name = "CodeGenerationAgent"
    
    def generate_code(
        self,
        query: str,
        intent_result: Dict[str, Any],
        schema_info: Dict[str, Any]
    ) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        """
        Generate Pandas code to answer the user's query.
        
        Args:
            query: User's natural language question
            intent_result: Intent detection result
            schema_info: CSV schema information
        
        Returns:
            Tuple of (success, code_result, error_message)
        """
        try:
            # Use Gemini to generate code
            code_result = gemini_service.generate_pandas_code(query, intent_result, schema_info)
            
            # Validate generated code
            is_valid, validation_error = validate_pandas_code(code_result['pandas_code'])
            
            if not is_valid:
                return False, None, f"Generated code failed validation: {validation_error}"
            
            # Ensure result variable is assigned
            if 'result' not in code_result['pandas_code']:
                # Wrap the code to assign to result
                code_result['pandas_code'] = f"result = {code_result['pandas_code']}"
            
            return True, code_result, None
            
        except Exception as e:
            return False, None, f"Code generation error: {str(e)}"
    
    def optimize_code(self, pandas_code: str) -> str:
        """
        Optimize generated Pandas code for better performance.
        
        Args:
            pandas_code: Original Pandas code
        
        Returns:
            Optimized code
        """
        # Simple optimizations
        optimized = pandas_code
        
        # Use vectorized operations where possible
        # Add more optimization rules as needed
        
        return optimized
    
    def add_error_handling(self, pandas_code: str) -> str:
        """
        Add error handling to Pandas code.
        
        Args:
            pandas_code: Original Pandas code
        
        Returns:
            Code with error handling
        """
        wrapped_code = f"""
try:
    {pandas_code}
except KeyError as e:
    result = f"Column not found: {{e}}"
except ValueError as e:
    result = f"Value error: {{e}}"
except Exception as e:
    result = f"Error: {{e}}"
"""
        return wrapped_code

# Create global instance
code_generation_agent = CodeGenerationAgent()
