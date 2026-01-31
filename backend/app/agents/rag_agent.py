from typing import Dict, Any, Tuple, Optional, List
import re
import pandas as pd
from app.services.pandas_service import pandas_service
from app.services.cache_service import cache_service
from app.core.config import settings
from app.utils.dynamic_column_matcher import dynamic_column_matcher
import logging

logger = logging.getLogger(__name__)

class RAGAgent:
    """
    RAG (Retrieval-Augmented Generation) File Reading Agent.
    
    CRITICAL RULES:
    - Retrieve relevant data samples from files stored in database
    - Use retrieval-based logic (RAG) from rag_query_IVF.sql
    - Return only factual, relevant rows or snippets
    - Do NOT summarize or hallucinate
    - All observations must be strictly based on retrieved data
    """
    
    def __init__(self, rag_file_path: str = "D:\\IVF\\rag_query_IVF.sql"):
        self.name = "RAGAgent"
        self.rag_file_path = rag_file_path
        self.patterns = {}
        self._load_patterns()
    
    def _load_patterns(self):
        """
        Load and parse query patterns from rag_query_IVF.sql file.
        Extracts column mappings, query patterns, and examples.
        """
        try:
            with open(self.rag_file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Parse patterns from SQL file
            self.patterns = self._parse_sql_patterns(content)
            logger.info(f"[RAGAgent] Loaded {len(self.patterns)} query patterns from RAG file")
            
        except FileNotFoundError:
            logger.warning(f"[RAGAgent] RAG file not found: {self.rag_file_path}")
            self.patterns = {}
        except Exception as e:
            logger.error(f"[RAGAgent] Error loading RAG patterns: {str(e)}")
            self.patterns = {}
    
    def _parse_sql_patterns(self, content: str) -> Dict[str, Any]:
        """
        Parse SQL content to extract query patterns and column mappings.
        NOW USES DYNAMIC COLUMN MATCHING - no hardcoded column names!
        
        Args:
            content: SQL file content
        
        Returns:
            Dictionary of patterns with metadata
        """
        # Return empty dict - we'll use dynamic_column_matcher instead
        # This method is kept for backward compatibility
        return {}
    
    def match_query_to_patterns(
        self,
        query: str,
        available_columns: List[str],
        top_k: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Match user query to known RAG patterns using DYNAMIC COLUMN MATCHING.
        
        Args:
            query: User's natural language query
            available_columns: Actual column names from CSV
            top_k: Number of top matches to return
        
        Returns:
            List of matched patterns with dynamically discovered columns
        """
        # Use dynamic column matcher
        match_result = dynamic_column_matcher.match_query_to_columns(
            query,
            available_columns,
            top_k=top_k
        )
        
        # Convert to expected format
        matches = []
        if match_result['suggested_columns']:
            for col in match_result['suggested_columns']:
                hint = match_result['column_hints'].get(col, {})
                matches.append({
                    'pattern_name': match_result['matched_patterns'][0] if match_result['matched_patterns'] else 'dynamic',
                    'score': int(hint.get('confidence', 0.5) * 100),
                    'matched_keywords': hint.get('matched_terms', []),
                    'column': col,  # DYNAMICALLY DISCOVERED!
                    'type': hint.get('type', 'text'),
                    'description': hint.get('description', 'Dynamically matched column')
                })
        
        return matches
    
    def retrieve_data_samples(
        self,
        file_id: str,
        pattern: Dict[str, Any],
        limit: int = 10
    ) -> Tuple[bool, Optional[pd.DataFrame], Optional[str]]:
        """
        Retrieve relevant data samples based on matched pattern.
        
        Args:
            file_id: File identifier
            pattern: Matched pattern information
            limit: Maximum number of samples to retrieve
        
        Returns:
            Tuple of (success, data_samples, error_message)
        """
        try:
            df = pandas_service.get_dataframe(file_id)
            if df is None:
                return False, None, "DataFrame not found"
            
            column = pattern['column']
            
            # Check if column exists
            if column not in df.columns:
                return False, None, f"Column '{column}' not found in data"
            
            # Retrieve samples based on pattern type
            samples = df[[column]].dropna().head(limit)
            
            return True, samples, None
            
        except Exception as e:
            logger.error(f"[RAGAgent] Error retrieving samples: {str(e)}")
            return False, None, f"Sample retrieval error: {str(e)}"
    
    def generate_observations(
        self,
        query: str,
        file_id: str,
        matched_patterns: List[Dict[str, Any]],
        schema_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate factual observations based on retrieved data.
        
        CRITICAL: Only return observations based on actual data.
        No summarization, no hallucination.
        
        Args:
            query: User query
            file_id: File identifier
            matched_patterns: Matched RAG patterns
            schema_info: Schema information
        
        Returns:
            Observations dictionary
        """
        result = {
            'relevant_patterns': [],
            'suggested_columns': [],
            'observations': [],
            'confidence': 0.0,
            'column_hints': {}
        }
        
        if not matched_patterns:
            return result
        
        # Process top matched pattern
        top_pattern = matched_patterns[0]
        result['relevant_patterns'].append(top_pattern['pattern_name'])
        result['suggested_columns'].append(top_pattern['column'])
        
        # Add column-specific hints based on pattern type
        column = top_pattern['column']
        pattern_type = top_pattern['type']
        
        result['column_hints'][column] = {
            'type': pattern_type,
            'description': top_pattern['description']
        }
        
        # Add specific handling instructions
        if pattern_type == 'semicolon_separated':
            result['column_hints'][column]['handling'] = "Use LIKE pattern with %;value;% for matching"
            result['observations'].append(
                f"Column '{column}' contains semicolon-separated values. Use pattern matching."
            )
        elif pattern_type == 'temporal':
            result['column_hints'][column]['handling'] = "Use YEAR() or date functions for temporal queries"
            result['observations'].append(
                f"Column '{column}' is a date/timestamp. Use temporal functions."
            )
        elif pattern_type == 'nullable':
            result['column_hints'][column]['handling'] = "NULL values have specific meaning"
            result['observations'].append(
                f"Column '{column}' uses NULL for specific status. Check NULL handling."
            )
        elif pattern_type == 'binary':
            result['column_hints'][column]['handling'] = "Binary column: 0 = No/False, 1 = Yes/True"
            result['observations'].append(
                f"Column '{column}' is binary (0/1). 0 = No, 1 = Yes."
            )
        elif pattern_type == 'derived':
            result['column_hints'][column]['handling'] = "Derived field - use related columns"
            result['observations'].append(
                f"Status is derived from '{column}' and related date columns."
            )
        
        # Special case: Location queries
        if top_pattern['pattern_name'] == 'location_state':
            result['observations'].append(
                "IMPORTANT: Use 'state___current_address' column (NOT 'state') for better data coverage."
            )
        
        # Calculate confidence based on match score
        result['confidence'] = min(top_pattern['score'] / 3.0, 1.0)
        
        return result
    
    def analyze_query(
        self,
        query: str,
        file_id: str,
        schema_info: Dict[str, Any]
    ) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        """
        Main analysis method - match query to patterns and generate observations.
        NOW USES DYNAMIC COLUMN MATCHING!
        
        Args:
            query: User query
            file_id: File identifier
            schema_info: Schema information
        
        Returns:
            Tuple of (success, analysis_result, error_message)
        """
        try:
            logger.info(f"[RAGAgent] ========== STARTING DYNAMIC MATCHING ==========")
            logger.info(f"[RAGAgent] Query: {query}")
            
            # Get available columns from schema
            available_columns = [col['name'] for col in schema_info.get('columns', [])]
            logger.info(f"[RAGAgent] Found {len(available_columns)} columns in schema")
            logger.info(f"[RAGAgent] First 5 columns: {available_columns[:5]}")
            logger.info(f"[RAGAgent] Sample columns with 'vulner': {[c for c in available_columns if 'vulner' in c.lower()]}")
            logger.info(f"[RAGAgent] Sample columns with 'supervis': {[c for c in available_columns if 'supervis' in c.lower()]}")
            
            # Match query to patterns with DYNAMIC COLUMN DISCOVERY
            logger.info(f"[RAGAgent] Calling dynamic column matcher...")
            matched_patterns = self.match_query_to_patterns(
                query,
                available_columns,
                top_k=3
            )
            
            logger.info(f"[RAGAgent] Dynamic matching found {len(matched_patterns)} patterns")
            if matched_patterns:
                logger.info(f"[RAGAgent] Top match: {matched_patterns[0]['column']} (confidence: {matched_patterns[0]['score']}%)")
                logger.info(f"[RAGAgent] All matches: {[(m['column'], m['score']) for m in matched_patterns]}")
            else:
                logger.warning(f"[RAGAgent] No patterns matched!")
            
            # Generate observations
            observations = self.generate_observations(
                query, file_id, matched_patterns, schema_info
            )
            
            logger.info(f"[RAGAgent] ========== DYNAMIC MATCHING COMPLETE ==========")
            return True, observations, None
            
        except Exception as e:
            logger.error(f"[RAGAgent] Analysis error: {str(e)}")
            import traceback
            logger.error(f"[RAGAgent] Traceback: {traceback.format_exc()}")
            return False, None, f"RAG analysis error: {str(e)}"

# Create global instance
rag_agent = RAGAgent()
