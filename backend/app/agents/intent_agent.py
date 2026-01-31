from typing import Dict, Any, Tuple, Optional, List
from app.services.gemini_service import gemini_service
from app.services.cache_service import cache_service
from app.core.config import settings

class IntentAgent:
    """
    Agent responsible for understanding user queries and identifying intent.
    Combines query understanding and intent identification into a single agent.
    """
    
    def __init__(self):
        self.name = "IntentAgent"
        self.supported_intents = [
            "count",
            "filter",
            "aggregation",
            "statistical_analysis",
            "comparison",
            "column_lookup",
            "data_quality",
            "correlation",
            "time_series",
            "visualization"
        ]
    
    def analyze_query(
        self, 
        query: str, 
        schema_info: Dict[str, Any],
        context: Optional[List[Dict[str, str]]] = None
    ) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        """
        Analyze user query and detect intent.
        
        Args:
            query: User's natural language question
            schema_info: CSV schema information
            context: Previous conversation context
        
        Returns:
            Tuple of (success, intent_result, error_message)
        """
        # Check cache
        cache_key = f"intent_{query}_{schema_info.get('row_count', 0)}"
        if settings.ENABLE_CACHE:
            cached_intent = cache_service.get(cache_key)
            if cached_intent:
                return True, cached_intent, None
        
        try:
            # Use Gemini to detect intent
            intent_result = gemini_service.detect_intent(query, schema_info)
            
            # Validate intent
            if intent_result['intent'] not in self.supported_intents and intent_result['intent'] != 'unknown':
                intent_result['intent'] = 'unknown'
                intent_result['clarification_needed'] = True
                intent_result['clarification_message'] = "I'm not sure what you're asking. Could you rephrase?"
            
            # Cache the result
            if settings.ENABLE_CACHE and intent_result['confidence'] > 0.7:
                cache_service.set(intent_result, cache_key)
            
            return True, intent_result, None
            
        except Exception as e:
            return False, None, f"Intent detection error: {str(e)}"
    
    def extract_entities(self, query: str, intent: str) -> Dict[str, Any]:
        """
        Extract entities from query based on intent.
        
        Args:
            query: User query
            intent: Detected intent
        
        Returns:
            Dictionary of extracted entities
        """
        entities = {}
        
        # Simple entity extraction (can be enhanced with NER)
        query_lower = query.lower()
        
        # Extract comparison operators
        if any(op in query_lower for op in ['greater than', '>', 'more than', 'above']):
            entities['operator'] = '>'
        elif any(op in query_lower for op in ['less than', '<', 'fewer than', 'below']):
            entities['operator'] = '<'
        elif any(op in query_lower for op in ['equal to', '=', 'equals', 'is']):
            entities['operator'] = '=='
        
        # Extract aggregation functions
        if 'average' in query_lower or 'mean' in query_lower:
            entities['aggregation'] = 'mean'
        elif 'sum' in query_lower or 'total' in query_lower:
            entities['aggregation'] = 'sum'
        elif 'maximum' in query_lower or 'max' in query_lower or 'highest' in query_lower:
            entities['aggregation'] = 'max'
        elif 'minimum' in query_lower or 'min' in query_lower or 'lowest' in query_lower:
            entities['aggregation'] = 'min'
        elif 'count' in query_lower or 'how many' in query_lower:
            entities['aggregation'] = 'count'
        
        return entities
    
    def needs_clarification(self, intent_result: Dict[str, Any]) -> bool:
        """
        Check if query needs clarification.
        
        Args:
            intent_result: Intent detection result
        
        Returns:
            True if clarification is needed
        """
        return (
            intent_result.get('clarification_needed', False) or
            intent_result.get('confidence', 0) < 0.5 or
            intent_result.get('intent') == 'unknown'
        )
    
    def generate_clarification_questions(self, query: str, schema_info: Dict[str, Any]) -> List[str]:
        """
        Generate clarification questions for ambiguous queries.
        
        Args:
            query: User query
            schema_info: CSV schema information
        
        Returns:
            List of clarification questions
        """
        questions = []
        
        # Check if query mentions columns that don't exist
        available_columns = [col['name'] for col in schema_info['columns']]
        
        questions.append(f"I have these columns available: {', '.join(available_columns)}. Which one are you interested in?")
        
        return questions

# Create global instance
intent_agent = IntentAgent()
