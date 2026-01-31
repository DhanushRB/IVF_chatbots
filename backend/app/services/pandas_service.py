import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import os
import datetime
import warnings
from app.core.config import settings

class PandasService:
    def __init__(self):
        """Initialize Pandas service."""
        self.dataframes = {}  # In-memory cache of DataFrames by file_id
    
    def read_file(self, file_path: str, file_id: str) -> Tuple[bool, Optional[pd.DataFrame], Optional[str]]:
        """
        Read CSV or Excel file into Pandas DataFrame.
        
        Args:
            file_path: Path to file
            file_id: Unique file identifier
        
        Returns:
            Tuple of (success, dataframe, error_message)
        """
        try:
            # Check file extension
            file_ext = os.path.splitext(file_path)[1].lower()
            
            # Check file size
            file_size = os.path.getsize(file_path)
            max_size = settings.MAX_FILE_SIZE_MB * 1024 * 1024
            
            if file_size > max_size and file_ext == '.csv':
                # Use chunked reading for large CSV files
                chunks = []
                for chunk in pd.read_csv(file_path, chunksize=10000):
                    chunks.append(chunk)
                df = pd.concat(chunks, ignore_index=True)
            elif file_ext == '.csv':
                # Read CSV
                df = pd.read_csv(file_path)
            elif file_ext in ['.xlsx', '.xls']:
                # Read Excel
                df = pd.read_excel(file_path)
            else:
                return False, None, f"Unsupported file extension: {file_ext}"
            
            # Cache the DataFrame
            self.dataframes[file_id] = df
            
            return True, df, None
            
        except Exception as e:
            return False, None, f"Error reading file: {str(e)}"
    
    def get_dataframe(self, file_id: str) -> Optional[pd.DataFrame]:
        """Get cached DataFrame by file_id."""
        return self.dataframes.get(file_id)
    
    def analyze_schema(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze DataFrame schema and extract metadata.
        
        Args:
            df: Pandas DataFrame
        
        Returns:
            Schema information dictionary
        """
        columns_info = []
        numeric_columns = []
        categorical_columns = []
        date_columns = []
        
        for col in df.columns:
            col_info = {
                "name": col,
                "dtype": str(df[col].dtype),
                "nullable": bool(df[col].isnull().any()),
                "unique_count": int(df[col].nunique()),
                "sample_values": df[col].dropna().head(5).tolist()
            }
            columns_info.append(col_info)
            
            # Categorize columns
            if pd.api.types.is_numeric_dtype(df[col]):
                numeric_columns.append(col)
            elif pd.api.types.is_datetime64_any_dtype(df[col]):
                date_columns.append(col)
            else:
                # Try to parse as datetime
                try:
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", UserWarning)
                        pd.to_datetime(df[col].dropna().head(100))
                    date_columns.append(col)
                except:
                    categorical_columns.append(col)
        
        # Get preview (first 10 rows)
        preview = self._sanitize_for_json(df.head(10).to_dict('records'))
        
        # Calculate memory usage
        memory_mb = df.memory_usage(deep=True).sum() / (1024 * 1024)
        
        return {
            "columns": self._sanitize_for_json(columns_info),
            "row_count": len(df),
            "column_count": len(df.columns),
            "memory_size_mb": round(memory_mb, 2),
            "numeric_columns": numeric_columns,
            "categorical_columns": categorical_columns,
            "date_columns": date_columns,
            "preview": preview
        }

    def _sanitize_for_json(self, data: Any) -> Any:
        """
        Recursively sanitize data to be JSON serializable.
        Converts Timestamps to strings, NumPy types to Python types.
        """
        if isinstance(data, dict):
            return {k: self._sanitize_for_json(v) for k, v in data.items()}
        elif isinstance(data, (list, tuple)):
            return [self._sanitize_for_json(v) for v in data]
        elif isinstance(data, (pd.Timestamp, datetime.datetime, datetime.date)):
            return data.isoformat()
        elif isinstance(data, (np.integer, np.floating)):
            return data.item()
        elif isinstance(data, np.ndarray):
            return self._sanitize_for_json(data.tolist())
        elif pd.isna(data):
            return None
        return data
    
    def execute_query(self, file_id: str, pandas_code: str) -> Tuple[bool, Any, Optional[str]]:
        """
        Execute Pandas code on cached DataFrame.
        
        Args:
            file_id: File identifier
            pandas_code: Pandas code to execute
        
        Returns:
            Tuple of (success, result, error_message)
        """
        df = self.get_dataframe(file_id)
        if df is None:
            return False, None, "DataFrame not found in cache"
        
        try:
            # Create execution namespace
            namespace = {
                'df': df,
                'pd': pd,
                'np': np
            }
            
            # Execute code
            exec(pandas_code, namespace)
            
            # Get result
            result = namespace.get('result')
            
            return True, result, None
            
        except Exception as e:
            return False, None, f"Execution error: {str(e)}"
    
    def format_result(self, result: Any) -> str:
        """
        Format execution result for display.
        
        Args:
            result: Result from Pandas execution
        
        Returns:
            Formatted string representation
        """
        if result is None:
            return "No result"
        
        if isinstance(result, (int, float, str, bool)):
            return str(result)
        
        if isinstance(result, pd.DataFrame):
            if len(result) > 20:
                return result.head(20).to_string() + f"\n\n... ({len(result)} total rows)"
            return result.to_string()
        
        if isinstance(result, pd.Series):
            if len(result) > 20:
                return result.head(20).to_string() + f"\n\n... ({len(result)} total values)"
            return result.to_string()
        
        if isinstance(result, (list, tuple)):
            if len(result) > 20:
                return str(result[:20]) + f"\n\n... ({len(result)} total items)"
            return str(result)
        
        return str(result)
    
    def clear_cache(self, file_id: Optional[str] = None):
        """
        Clear DataFrame cache.
        
        Args:
            file_id: Specific file to clear, or None to clear all
        """
        if file_id:
            self.dataframes.pop(file_id, None)
        else:
            self.dataframes.clear()
    
    def export_result(self, result: Any, output_path: str) -> Tuple[bool, Optional[str]]:
        """
        Export query result to CSV file.
        
        Args:
            result: Query result (DataFrame or Series)
            output_path: Path to save CSV
        
        Returns:
            Tuple of (success, error_message)
        """
        try:
            if isinstance(result, pd.DataFrame):
                result.to_csv(output_path, index=False)
            elif isinstance(result, pd.Series):
                result.to_csv(output_path, index=True, header=True)
            else:
                return False, "Result is not exportable (not a DataFrame or Series)"
            
            return True, None
            
        except Exception as e:
            return False, f"Export error: {str(e)}"

# Create global instance
pandas_service = PandasService()
