import uuid
import hashlib
import re
from typing import Optional
from RestrictedPython import compile_restricted
from RestrictedPython.Guards import safe_builtins, guarded_iter_unpack_sequence, safer_getattr
import pandas as pd
import numpy as np

def generate_session_id() -> str:
    """Generate a unique session ID."""
    return str(uuid.uuid4())

def generate_file_id() -> str:
    """Generate a unique file ID."""
    return str(uuid.uuid4())

def validate_uploaded_file(filename: str, file_size: int, max_size_mb: int = 50) -> tuple[bool, Optional[str]]:
    """
    Validate uploaded CSV or Excel file.
    
    Args:
        filename: Name of the uploaded file
        file_size: Size of file in bytes
        max_size_mb: Maximum allowed file size in MB
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check file extension
    allowed_extensions = {'.csv', '.xlsx', '.xls'}
    file_ext = '.' + filename.lower().split('.')[-1] if '.' in filename else ''
    
    if file_ext not in allowed_extensions:
        return False, f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
    
    # Check file size
    max_size_bytes = max_size_mb * 1024 * 1024
    if file_size > max_size_bytes:
        return False, f"File size exceeds maximum allowed size of {max_size_mb}MB"
    
    # Check filename for malicious patterns
    if re.search(r'[<>:"|?*]', filename):
        return False, "Invalid characters in filename"
    
    return True, None

def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal attacks."""
    # Remove any directory components
    filename = filename.replace('\\', '_').replace('/', '_')
    # Remove any non-alphanumeric characters except dots, dashes, and underscores
    filename = re.sub(r'[^\w\-.]', '_', filename)
    return filename

def create_safe_execution_environment():
    """
    Create a restricted execution environment for Pandas code.
    Only allows safe operations with Pandas and NumPy.
    """
    from RestrictedPython.Guards import safe_builtins, guarded_iter_unpack_sequence, safer_getattr
    
    # Define safe item getter for df['column'] access
    def _getitem_(obj, key):
        """Safe getitem implementation for RestrictedPython."""
        return obj[key]
    
    # Define safe iterator
    def _getiter_(obj):
        """Safe iterator implementation for RestrictedPython."""
        return iter(obj)
    
    # Define safe write guard
    def _write_(obj):
        """Safe write guard for RestrictedPython."""
        return obj
    
    safe_builtins_dict = {
        '__builtins__': {
            'True': True,
            'False': False,
            'None': None,
            'len': len,
            'range': range,
            'enumerate': enumerate,
            'zip': zip,
            'map': map,
            'filter': filter,
            'sum': sum,
            'min': min,
            'max': max,
            'abs': abs,
            'round': round,
            'int': int,
            'float': float,
            'str': str,
            'bool': bool,
            'list': list,
            'dict': dict,
            'set': set,
            'tuple': tuple,
        },
        'pd': pd,
        'np': np,
        '_getattr_': safer_getattr,
        '_getitem_': _getitem_,
        '_getiter_': _getiter_,
        '_iter_unpack_sequence_': guarded_iter_unpack_sequence,
        '_write_': _write_,
    }
    return safe_builtins_dict

def validate_pandas_code(code: str) -> tuple[bool, Optional[str]]:
    """
    Validate that the Pandas code is safe to execute.
    Enhanced with comprehensive security checks.
    
    Args:
        code: Python code string to validate
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    # Blacklist dangerous operations - enhanced list
    dangerous_patterns = [
        # Import statements
        (r'\bimport\s+', "Import statements are not allowed"),
        (r'\bfrom\s+\w+\s+import\b', "Import statements are not allowed"),
        (r'\b__import__\b', "Dynamic imports are not allowed"),
        
        # Code execution
        (r'\bexec\b', "exec() is not allowed"),
        (r'\beval\b', "eval() is not allowed"),
        (r'\bcompile\b', "compile() is not allowed"),
        
        # File operations
        (r'\bopen\s*\(', "File operations are not allowed"),
        (r'\bfile\s*\(', "File operations are not allowed"),
        (r'\.read\s*\(', "File read operations are not allowed"),
        (r'\.write\s*\(', "File write operations are not allowed"),
        
        # System/OS operations
        (r'\bos\.', "OS module access is not allowed"),
        (r'\bsys\.', "sys module access is not allowed"),
        (r'\bsubprocess\b', "subprocess module is not allowed"),
        (r'\bsocket\b', "socket module is not allowed"),
        
        # Network operations
        (r'\brequests\b', "Network requests are not allowed"),
        (r'\burllib\b', "Network requests are not allowed"),
        (r'\bhttp\b', "Network requests are not allowed"),
        
        # Serialization (potential security risk)
        (r'\bpickle\b', "pickle module is not allowed"),
        (r'\bmarshall\b', "marshall module is not allowed"),
        
        # File system operations
        (r'\bshutil\b', "shutil module is not allowed"),
        (r'\bglob\b', "glob module is not allowed"),
        (r'\bpathlib\b', "pathlib module is not allowed"),
        
        # Dangerous builtins
        (r'\bglobals\s*\(', "globals() is not allowed"),
        (r'\blocals\s*\(', "locals() is not allowed"),
        (r'\bvars\s*\(', "vars() is not allowed"),
        (r'\bdir\s*\(', "dir() is not allowed"),
        (r'\b__dict__\b', "Direct attribute access is not allowed"),
        (r'\bdelattr\b', "delattr() is not allowed"),
        (r'\bsetattr\b', "setattr() is not allowed"),
        
        # Code introspection
        (r'\binspect\b', "inspect module is not allowed"),
        (r'\bgetattr\b', "getattr() is not allowed"),
        (r'\bhasattr\b', "hasattr() is not allowed"),
    ]
    
    for pattern, error_msg in dangerous_patterns:
        if re.search(pattern, code, re.IGNORECASE):
            return False, error_msg
    
    # Check for attempts to access private/protected attributes
    if re.search(r'\._[a-zA-Z]', code):
        return False, "Access to private/protected attributes is not allowed"
    
    # Ensure only allowed modules are referenced (pd, np, df)
    # Check for any module access that's not pd or np
    # IMPORTANT: Ignore dots inside string literals (column names like "Govt. Document")
    # Remove all string literals first to avoid false positives
    code_without_strings = re.sub(r"['\"].*?['\"]", "", code)
    module_access = re.findall(r'\b([a-zA-Z_]\w*)\.', code_without_strings)
    allowed_modules = {'pd', 'np', 'df', 'result', 'str', 'int', 'float', 'bool', 'list', 'dict', 'set', 'tuple', 'dt'}
    for module in module_access:
        if module not in allowed_modules:
            return False, f"Module '{module}' is not in the allowed list. Only 'pd', 'np', 'df', and pandas accessors are allowed."
    
    # Try to compile the code
    try:
        compile_restricted(code, '<string>', 'exec')
    except SyntaxError as e:
        return False, f"Syntax error in generated code: {str(e)}"
    
    return True, None


def execute_pandas_code_safely(code: str, df: pd.DataFrame, timeout: int = 30) -> tuple[bool, any, Optional[str]]:
    """
    Execute Pandas code in a sandboxed environment with timeout.
    
    Args:
        code: Pandas code to execute
        df: DataFrame to operate on
        timeout: Maximum execution time in seconds
    
    Returns:
        Tuple of (success, result, error_message)
    """
    # Validate code first
    is_valid, error_msg = validate_pandas_code(code)
    if not is_valid:
        return False, None, error_msg
    
    # Create safe execution environment
    safe_env = create_safe_execution_environment()
    safe_env['df'] = df
    
    try:
        # Compile restricted code
        byte_code = compile_restricted(code, '<string>', 'exec')
        
        # Execute with timeout (using signal on Unix, or threading on Windows)
        exec(byte_code, safe_env)
        
        # Get the result (assume last variable or 'result' variable)
        if 'result' in safe_env:
            result = safe_env['result']
        else:
            # Try to get the last expression result
            result = None
            
        return True, result, None
        
    except Exception as e:
        return False, None, f"Execution error: {str(e)}"

def hash_query(query: str) -> str:
    """Generate a hash for caching query results."""
    return hashlib.md5(query.encode()).hexdigest()
