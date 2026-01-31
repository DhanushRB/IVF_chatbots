from typing import Dict, Any, Tuple, Optional, List
import requests
from app.services.cache_service import cache_service
from app.core.config import settings

# Optional fuzzy matching - fallback to simple matching if not available
try:
    from fuzzywuzzy import fuzz
    FUZZY_AVAILABLE = True
except ImportError:
    FUZZY_AVAILABLE = False
    # Simple fallback fuzzy matching
    def simple_ratio(s1: str, s2: str) -> int:
        """Simple string similarity ratio"""
        s1, s2 = s1.lower(), s2.lower()
        if s1 == s2:
            return 100
        if s1 in s2 or s2 in s1:
            return 80
        # Count common words
        words1 = set(s1.split())
        words2 = set(s2.split())
        if words1 & words2:
            return 60
        return 0
    
    class fuzz:
        @staticmethod
        def ratio(s1: str, s2: str) -> int:
            return simple_ratio(s1, s2)

import logging

logger = logging.getLogger(__name__)

class FieldMetadataAgent:
    """
    Agent responsible for fetching field metadata from external APIs.
    Maps human-readable labels to actual field names.
    Provides data types and allowed choices.
    
    IMPORTANT RULES:
    - No assumptions or hallucinations
    - Use only actual API responses
    - Cache metadata for performance
    - Fallback to schema-only mode if API unavailable
    """
    
    def __init__(self):
        self.name = "FieldMetadataAgent"
        self.api_enabled = getattr(settings, 'FIELD_METADATA_API_ENABLED', False)
        self.api_url = getattr(settings, 'FIELD_METADATA_API_URL', None)
        self.api_key = getattr(settings, 'FIELD_METADATA_API_KEY', None)
    
    def fetch_field_metadata(
        self, 
        source: str = "default"
    ) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        """
        Fetch field metadata from external API (e.g., Freshworks).
        
        Args:
            source: Data source identifier (e.g., "freshworks", "salesforce")
        
        Returns:
            Tuple of (success, metadata, error_message)
        """
        # Check cache first
        cache_key = f"field_metadata_{source}"
        if settings.ENABLE_CACHE:
            cached_metadata = cache_service.get(cache_key)
            if cached_metadata:
                logger.info(f"[FieldMetadataAgent] Using cached metadata for {source}")
                return True, cached_metadata, None
        
        # If API not enabled, return empty metadata
        if not self.api_enabled or not self.api_url:
            logger.info("[FieldMetadataAgent] API not enabled, using schema-only mode")
            return True, {"fields": [], "mode": "schema_only"}, None
        
        try:
            # Make API request
            headers = {}
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'
            
            response = requests.get(
                self.api_url,
                headers=headers,
                timeout=10
            )
            
            if response.status_code != 200:
                logger.warning(f"[FieldMetadataAgent] API returned status {response.status_code}")
                return True, {"fields": [], "mode": "schema_only"}, None
            
            # Parse response
            api_data = response.json()
            metadata = self._parse_api_response(api_data)
            
            # Cache the result
            if settings.ENABLE_CACHE:
                cache_service.set(metadata, cache_key, ttl=3600)  # Cache for 1 hour
            
            logger.info(f"[FieldMetadataAgent] Fetched {len(metadata['fields'])} fields from API")
            return True, metadata, None
            
        except requests.exceptions.RequestException as e:
            logger.error(f"[FieldMetadataAgent] API request failed: {str(e)}")
            return True, {"fields": [], "mode": "schema_only"}, None
        except Exception as e:
            logger.error(f"[FieldMetadataAgent] Error fetching metadata: {str(e)}")
            return False, None, f"Metadata fetch error: {str(e)}"
    
    def _parse_api_response(self, api_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse API response into standardized format.
        
        Args:
            api_data: Raw API response
        
        Returns:
            Standardized metadata dictionary
        """
        fields = []
        
        # Example parsing for Freshworks-like API
        # Adjust based on actual API structure
        if 'fields' in api_data:
            for field in api_data['fields']:
                fields.append({
                    'label': field.get('label', ''),
                    'field_name': field.get('name', field.get('id', '')),
                    'type': field.get('type', 'text'),
                    'choices': field.get('choices', []),
                    'required': field.get('required', False),
                    'description': field.get('description', '')
                })
        
        return {
            'fields': fields,
            'mode': 'api',
            'source': api_data.get('source', 'unknown')
        }
    
    def map_label_to_field(
        self,
        label: str,
        metadata: Dict[str, Any],
        schema_columns: List[str],
        threshold: int = 80
    ) -> Tuple[Optional[str], float, List[Dict[str, Any]]]:
        """
        Map human-readable label to actual field name.
        Uses fuzzy matching to find best match.
        
        Args:
            label: Human-readable label from query
            metadata: Field metadata from API
            schema_columns: Actual column names from CSV schema
            threshold: Minimum fuzzy match score (0-100)
        
        Returns:
            Tuple of (matched_field_name, confidence, alternatives)
        """
        if not label:
            return None, 0.0, []
        
        label_lower = label.lower().strip()
        matches = []
        
        # First, try exact match in metadata
        if metadata and metadata.get('mode') == 'api':
            for field in metadata.get('fields', []):
                field_label = field.get('label', '').lower()
                field_name = field.get('field_name', '')
                
                # Exact match
                if field_label == label_lower:
                    return field_name, 1.0, []
                
                # Fuzzy match
                score = fuzz.ratio(label_lower, field_label)
                if score >= threshold:
                    matches.append({
                        'field_name': field_name,
                        'label': field.get('label'),
                        'score': score / 100.0,
                        'source': 'metadata'
                    })
        
        # Also try fuzzy matching against schema columns
        for col in schema_columns:
            col_lower = col.lower()
            
            # Exact match
            if col_lower == label_lower:
                return col, 1.0, []
            
            # Fuzzy match
            score = fuzz.ratio(label_lower, col_lower)
            if score >= threshold:
                matches.append({
                    'field_name': col,
                    'label': col,
                    'score': score / 100.0,
                    'source': 'schema'
                })
        
        # Sort by score
        matches.sort(key=lambda x: x['score'], reverse=True)
        
        if matches:
            best_match = matches[0]
            alternatives = matches[1:4]  # Top 3 alternatives
            return best_match['field_name'], best_match['score'], alternatives
        
        return None, 0.0, []
    
    def get_field_info(
        self,
        field_name: str,
        metadata: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a specific field.
        
        Args:
            field_name: Field name to look up
            metadata: Field metadata
        
        Returns:
            Field information or None if not found
        """
        if not metadata or metadata.get('mode') != 'api':
            return None
        
        for field in metadata.get('fields', []):
            if field.get('field_name') == field_name:
                return field
        
        return None
    
    def analyze_fields(
        self,
        query: str,
        metadata: Dict[str, Any],
        schema_columns: List[str]
    ) -> Dict[str, Any]:
        """
        Analyze query and extract potential field references.
        
        Args:
            query: User query
            metadata: Field metadata
            schema_columns: Schema column names
        
        Returns:
            Analysis result with field mappings
        """
        result = {
            'referenced_fields': [],
            'confidence': 0.0,
            'needs_clarification': False,
            'suggestions': []
        }
        
        # Extract potential field references from query
        query_words = query.lower().split()
        
        # Try to match query words to fields
        for word in query_words:
            if len(word) < 3:  # Skip short words
                continue
            
            field_name, confidence, alternatives = self.map_label_to_field(
                word, metadata, schema_columns, threshold=70
            )
            
            if field_name and confidence > 0.7:
                result['referenced_fields'].append({
                    'field_name': field_name,
                    'matched_term': word,
                    'confidence': confidence
                })
        
        # Calculate overall confidence
        if result['referenced_fields']:
            result['confidence'] = sum(
                f['confidence'] for f in result['referenced_fields']
            ) / len(result['referenced_fields'])
        
        return result

# Create global instance
field_metadata_agent = FieldMetadataAgent()
