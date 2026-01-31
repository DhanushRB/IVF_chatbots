"""
RAG Knowledge Base Loader
Loads query patterns from database into RAG Agent
"""
from typing import Dict, Any, List, Optional
from sqlalchemy import text
from sqlalchemy.orm import Session
import logging

logger = logging.getLogger(__name__)

class RAGDatabaseLoader:
    """
    Loads RAG patterns from database instead of parsing SQL file.
    Provides faster access and easier pattern management.
    """
    
    def __init__(self):
        self.name = "RAGDatabaseLoader"
        self.patterns_cache = None
    
    def load_patterns_from_db(self, db: Session) -> Dict[str, Any]:
        """
        Load all active patterns from rag_knowledge_base table.
        
        Args:
            db: Database session
        
        Returns:
            Dictionary of patterns indexed by pattern_name
        """
        try:
            query = text("""
                SELECT 
                    pattern_name,
                    pattern_category,
                    keywords,
                    suggested_column,
                    column_type,
                    handling_instruction,
                    description,
                    example_query
                FROM rag_knowledge_base
                WHERE is_active = TRUE
                ORDER BY pattern_name
            """)
            
            result = db.execute(query)
            rows = result.fetchall()
            
            patterns = {}
            for row in rows:
                # Convert keywords string to list
                keywords = [k.strip() for k in row.keywords.split(',')]
                
                patterns[row.pattern_name] = {
                    'name': row.pattern_name,
                    'keywords': keywords,
                    'column': row.suggested_column,
                    'type': row.column_type,
                    'description': row.description,
                    'handling': row.handling_instruction,
                    'example': row.example_query,
                    'category': row.pattern_category
                }
            
            logger.info(f"[RAGDatabaseLoader] Loaded {len(patterns)} patterns from database")
            self.patterns_cache = patterns
            return patterns
            
        except Exception as e:
            logger.error(f"[RAGDatabaseLoader] Error loading patterns: {str(e)}")
            return {}
    
    def get_pattern_by_name(self, pattern_name: str, db: Session) -> Optional[Dict[str, Any]]:
        """
        Get a specific pattern by name.
        
        Args:
            pattern_name: Name of the pattern
            db: Database session
        
        Returns:
            Pattern dictionary or None
        """
        if not self.patterns_cache:
            self.load_patterns_from_db(db)
        
        return self.patterns_cache.get(pattern_name)
    
    def search_patterns_by_keywords(
        self, 
        keywords: List[str], 
        db: Session
    ) -> List[Dict[str, Any]]:
        """
        Search patterns by keywords.
        
        Args:
            keywords: List of keywords to search
            db: Database session
        
        Returns:
            List of matching patterns
        """
        try:
            # Build LIKE conditions for each keyword
            conditions = []
            params = {}
            for i, keyword in enumerate(keywords):
                param_name = f'keyword_{i}'
                conditions.append(f"keywords LIKE :{param_name}")
                params[param_name] = f'%{keyword}%'
            
            where_clause = ' OR '.join(conditions)
            
            query = text(f"""
                SELECT 
                    pattern_name,
                    pattern_category,
                    keywords,
                    suggested_column,
                    column_type,
                    handling_instruction,
                    description
                FROM rag_knowledge_base
                WHERE is_active = TRUE
                  AND ({where_clause})
                ORDER BY pattern_name
            """)
            
            result = db.execute(query, params)
            rows = result.fetchall()
            
            patterns = []
            for row in rows:
                keywords_list = [k.strip() for k in row.keywords.split(',')]
                patterns.append({
                    'name': row.pattern_name,
                    'keywords': keywords_list,
                    'column': row.suggested_column,
                    'type': row.column_type,
                    'description': row.description,
                    'handling': row.handling_instruction,
                    'category': row.pattern_category
                })
            
            return patterns
            
        except Exception as e:
            logger.error(f"[RAGDatabaseLoader] Error searching patterns: {str(e)}")
            return []
    
    def get_patterns_by_category(
        self, 
        category: str, 
        db: Session
    ) -> List[Dict[str, Any]]:
        """
        Get all patterns in a specific category.
        
        Args:
            category: Pattern category
            db: Database session
        
        Returns:
            List of patterns in category
        """
        try:
            query = text("""
                SELECT 
                    pattern_name,
                    keywords,
                    suggested_column,
                    column_type,
                    handling_instruction,
                    description
                FROM rag_knowledge_base
                WHERE is_active = TRUE
                  AND pattern_category = :category
                ORDER BY pattern_name
            """)
            
            result = db.execute(query, {'category': category})
            rows = result.fetchall()
            
            patterns = []
            for row in rows:
                keywords_list = [k.strip() for k in row.keywords.split(',')]
                patterns.append({
                    'name': row.pattern_name,
                    'keywords': keywords_list,
                    'column': row.suggested_column,
                    'type': row.column_type,
                    'description': row.description,
                    'handling': row.handling_instruction
                })
            
            return patterns
            
        except Exception as e:
            logger.error(f"[RAGDatabaseLoader] Error getting category patterns: {str(e)}")
            return []
    
    def get_all_categories(self, db: Session) -> List[str]:
        """
        Get list of all pattern categories.
        
        Args:
            db: Database session
        
        Returns:
            List of category names
        """
        try:
            query = text("""
                SELECT DISTINCT pattern_category
                FROM rag_knowledge_base
                WHERE is_active = TRUE
                ORDER BY pattern_category
            """)
            
            result = db.execute(query)
            rows = result.fetchall()
            
            return [row.pattern_category for row in rows]
            
        except Exception as e:
            logger.error(f"[RAGDatabaseLoader] Error getting categories: {str(e)}")
            return []

# Create global instance
rag_db_loader = RAGDatabaseLoader()
