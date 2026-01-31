from typing import Dict, Any, Tuple, Optional
import pandas as pd
from app.services.pandas_service import pandas_service
from app.services.cache_service import cache_service
from app.core.config import settings

class SchemaAgent:
    """
    Agent responsible for analyzing CSV and Excel files and extracting comprehensive schema information.
    Combines file preview and schema understanding into a single agent.
    """
    
    def __init__(self):
        self.name = "SchemaAgent"
    
    def analyze(self, file_path: str, file_id: str) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        """
        Analyze CSV or Excel file and extract schema information.
        
        Args:
            file_path: Path to file
            file_id: Unique file identifier
        
        Returns:
            Tuple of (success, schema_info, error_message)
        """
        # Check cache first
        if settings.ENABLE_CACHE:
            cached_schema = cache_service.get("schema", file_id)
            if cached_schema:
                return True, cached_schema, None
        
        # Read file
        success, df, error = pandas_service.read_file(file_path, file_id)
        
        if not success:
            return False, None, error
        
        # Analyze schema
        schema_info = pandas_service.analyze_schema(df)
        
        # Cache the result
        if settings.ENABLE_CACHE:
            cache_service.set(schema_info, "schema", file_id)
        
        return True, schema_info, None
    
    def get_column_info(self, file_id: str, column_name: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a specific column.
        
        Args:
            file_id: File identifier
            column_name: Name of the column
        
        Returns:
            Column information or None if not found
        """
        df = pandas_service.get_dataframe(file_id)
        if df is None or column_name not in df.columns:
            return None
        
        col = df[column_name]
        
        info = {
            "name": column_name,
            "dtype": str(col.dtype),
            "count": int(col.count()),
            "null_count": int(col.isnull().sum()),
            "unique_count": int(col.nunique()),
            "sample_values": col.dropna().head(10).tolist()
        }
        
        # Add statistics for numeric columns
        if pd.api.types.is_numeric_dtype(col):
            info.update({
                "min": float(col.min()) if not col.empty else None,
                "max": float(col.max()) if not col.empty else None,
                "mean": float(col.mean()) if not col.empty else None,
                "median": float(col.median()) if not col.empty else None,
                "std": float(col.std()) if not col.empty else None
            })
        
        return info
    
    def validate_columns(self, file_id: str, column_names: list) -> Tuple[bool, list, list]:
        """
        Validate that columns exist in the DataFrame.
        
        Args:
            file_id: File identifier
            column_names: List of column names to validate
        
        Returns:
            Tuple of (all_valid, valid_columns, invalid_columns)
        """
        df = pandas_service.get_dataframe(file_id)
        if df is None:
            return False, [], column_names
        
        valid = [col for col in column_names if col in df.columns]
        invalid = [col for col in column_names if col not in df.columns]
        
        return len(invalid) == 0, valid, invalid

# Create global instance
schema_agent = SchemaAgent()
