from typing import Dict, Any, List, Tuple, Optional
from difflib import SequenceMatcher
from app.services.gemini_service import gemini_service


class MappingAgent:
    """
    Agent responsible for mapping user query terms to actual dataset fields.
    This implements Step 5 of the pipeline: JSON/Field Mapping.
    """
    
    def __init__(self):
        self.name = "MappingAgent"
        # Common synonyms for data analysis terms
        self.synonym_map = {
            "salary": ["wage", "pay", "compensation", "income", "earnings"],
            "age": ["years old", "years", "age group"],
            "name": ["full name", "person", "individual"],
            "date": ["time", "when", "timestamp"],
            "count": ["number", "total", "amount"],
            "price": ["cost", "value", "amount"],
            "revenue": ["sales", "income", "earnings"],
            "profit": ["gain", "earnings", "net income"],
            "customer": ["client", "buyer", "purchaser"],
            "product": ["item", "goods", "merchandise"],
        }
    
    def map_query_to_fields(
        self,
        query: str,
        schema_info: Dict[str, Any],
        intent_result: Dict[str, Any]
    ) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        """
        Map user query terms to actual dataset fields.
        
        Args:
            query: User's natural language question
            schema_info: CSV schema information
            intent_result: Intent detection result
        
        Returns:
            Tuple of (success, mapping_result, error_message)
        """
        try:
            available_columns = [col['name'] for col in schema_info['columns']]
            query_lower = query.lower()
            
            # Extract potential column references from query
            mapped_columns = []
            confidence_scores = []
            
            # Method 1: Direct column name matching
            for col in available_columns:
                col_lower = col.lower()
                if col_lower in query_lower:
                    mapped_columns.append({
                        "query_term": col_lower,
                        "column_name": col,
                        "confidence": 1.0,
                        "method": "exact_match"
                    })
                    confidence_scores.append(1.0)
            
            # Method 2: Fuzzy matching for similar column names
            if not mapped_columns:
                words = query_lower.split()
                for word in words:
                    if len(word) > 3:  # Skip short words
                        best_match, best_score = self._find_best_column_match(word, available_columns)
                        if best_score > 0.7:  # Threshold for fuzzy matching
                            mapped_columns.append({
                                "query_term": word,
                                "column_name": best_match,
                                "confidence": best_score,
                                "method": "fuzzy_match"
                            })
                            confidence_scores.append(best_score)
            
            # Method 3: Synonym-based matching
            for base_term, synonyms in self.synonym_map.items():
                for synonym in synonyms:
                    if synonym in query_lower:
                        # Find column that contains base term
                        for col in available_columns:
                            if base_term in col.lower():
                                mapped_columns.append({
                                    "query_term": synonym,
                                    "column_name": col,
                                    "confidence": 0.85,
                                    "method": "synonym_match"
                                })
                                confidence_scores.append(0.85)
                                break
            
            # Method 4: Use Gemini for intelligent mapping if previous methods fail
            if not mapped_columns or (confidence_scores and max(confidence_scores) < 0.8):
                gemini_mapping = self._use_gemini_mapping(query, available_columns, intent_result)
                if gemini_mapping:
                    mapped_columns.extend(gemini_mapping)
            
            # Remove duplicates (keep highest confidence)
            unique_mappings = {}
            for mapping in mapped_columns:
                col_name = mapping['column_name']
                if col_name not in unique_mappings or mapping['confidence'] > unique_mappings[col_name]['confidence']:
                    unique_mappings[col_name] = mapping
            
            final_mappings = list(unique_mappings.values())
            
            # Build structured JSON result
            mapping_result = {
                "mapped_fields": final_mappings,
                "available_columns": available_columns,
                "mapping_confidence": sum(m['confidence'] for m in final_mappings) / len(final_mappings) if final_mappings else 0.0,
                "needs_clarification": len(final_mappings) == 0 or (len(final_mappings) > 1 and intent_result.get('intent') in ['filter', 'aggregation']),
                "suggestions": self._generate_field_suggestions(query, available_columns) if len(final_mappings) == 0 else []
            }
            
            return True, mapping_result, None
            
        except Exception as e:
            return False, None, f"Field mapping error: {str(e)}"
    
    def _find_best_column_match(self, term: str, columns: List[str]) -> Tuple[str, float]:
        """
        Find the best matching column for a term using fuzzy matching.
        
        Args:
            term: Search term
            columns: List of available column names
        
        Returns:
            Tuple of (best_match_column, similarity_score)
        """
        best_match = ""
        best_score = 0.0
        
        for col in columns:
            col_lower = col.lower()
            # Check if term is substring
            if term in col_lower:
                score = len(term) / len(col_lower)
                if score > best_score:
                    best_score = score
                    best_match = col
            else:
                # Use sequence matcher for fuzzy matching
                score = SequenceMatcher(None, term, col_lower).ratio()
                if score > best_score:
                    best_score = score
                    best_match = col
        
        return best_match, best_score
    
    def _use_gemini_mapping(
        self,
        query: str,
        available_columns: List[str],
        intent_result: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Use Gemini AI to intelligently map query terms to columns.
        
        Args:
            query: User query
            available_columns: Available column names
            intent_result: Intent detection result
        
        Returns:
            List of mapping dictionaries
        """
        try:
            # Use Gemini service to map fields
            mapping = gemini_service.map_query_to_columns(query, available_columns, intent_result)
            return mapping if mapping else []
        except Exception as e:
            print(f"Gemini mapping failed: {str(e)}")
            return []
    
    def _generate_field_suggestions(self, query: str, available_columns: List[str]) -> List[str]:
        """
        Generate field suggestions when mapping is ambiguous.
        
        Args:
            query: User query
            available_columns: Available column names
        
        Returns:
            List of suggested column names
        """
        suggestions = []
        query_words = set(query.lower().split())
        
        for col in available_columns:
            col_words = set(col.lower().replace('_', ' ').split())
            # If there's any word overlap, suggest this column
            if query_words & col_words:
                suggestions.append(col)
        
        return suggestions[:5]  # Limit to 5 suggestions
    
    def validate_field_mapping(
        self,
        mapping_result: Dict[str, Any],
        schema_info: Dict[str, Any]
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate that mapped fields exist in the schema.
        
        Args:
            mapping_result: Mapping result from map_query_to_fields
            schema_info: CSV schema information
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        available_columns = [col['name'] for col in schema_info['columns']]
        
        for mapping in mapping_result.get('mapped_fields', []):
            if mapping['column_name'] not in available_columns:
                return False, f"Mapped column '{mapping['column_name']}' does not exist in dataset"
        
        return True, None


# Create global instance
mapping_agent = MappingAgent()
