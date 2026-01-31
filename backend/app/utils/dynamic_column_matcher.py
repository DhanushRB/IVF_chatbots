"""
Dynamic Column Matcher
Intelligently matches query terms to CSV columns using keywords and fuzzy matching
"""
from typing import Dict, Any, List, Tuple, Optional
import re

class DynamicColumnMatcher:
    """
    Matches user query terms to actual CSV columns dynamically.
    No hardcoded column names - works with any CSV structure.
    """
    
    def __init__(self):
        self.name = "DynamicColumnMatcher"
        
        # Pattern definitions with flexible keywords
        self.pattern_definitions = {
            'government_documents': {
                'keywords': ['aadhar', 'aadhaar', 'bank account', 'ration card', 'voter id', 'pan card', 'documents', 'govt', 'issued'],
                'column_keywords': ['govt', 'government', 'document', 'issued', 'aadhar', 'aadhaar', 'id', 'card'],
                'type': 'semicolon_separated',
                'description': 'Government issued documents queries'
            },
            'enrollment_by_year': {
                'keywords': ['enrolled', 'enrollment', 'joined', 'joining', 'year', 'since', 'when'],
                'column_keywords': ['join', 'enroll', 'admission', 'date', 'year'],
                'type': 'temporal',
                'description': 'Enrollment trends by year'
            },
            'supervision_status': {
                'keywords': ['unsupervised', 'supervised', 'supervision', 'vulnerability', 'vulnerable'],
                'column_keywords': ['supervis', 'vulnerab', 'care', 'guardian'],
                'type': 'nullable',
                'description': 'Supervision and vulnerability status'
            },
            'school_type': {
                'keywords': ['government school', 'private school', 'govt school', 'school type'],
                'column_keywords': ['school', 'type', 'govt', 'private', 'government'],
                'type': 'categorical',
                'description': 'School type distribution'
            },
            'enrollment_status': {
                'keywords': ['dropped out', 'dropout', 'enrolled', 'not enrolled', 'left'],
                'column_keywords': ['drop', 'out', 'enroll', 'status', 'left'],
                'type': 'derived',
                'description': 'Enrollment status (derived from dates)'
            },
            'educational_activities': {
                'keywords': ['activities', 'excursion', 'educational', 'participated', 'program'],
                'column_keywords': ['activit', 'excursion', 'program', 'participated'],
                'type': 'text',
                'description': 'Educational activities participation'
            },
            'health_status': {
                'keywords': ['health', 'disease', 'pre-existing', 'differently abled', 'disability', 'medical'],
                'column_keywords': ['health', 'disease', 'medical', 'disability', 'abled'],
                'type': 'boolean',
                'description': 'Health and medical conditions'
            },
            'age_demographics': {
                'keywords': ['age', 'years old', 'age group', 'how old'],
                'column_keywords': ['age', 'birth', 'dob', 'year'],
                'type': 'numeric',
                'description': 'Age-based demographics'
            },
            'smartphone_access': {
                'keywords': ['smartphone', 'smart phone', 'mobile', 'phone access', 'whatsapp'],
                'column_keywords': ['smart', 'phone', 'mobile', 'whatsapp', 'device'],
                'type': 'binary',
                'description': 'Smartphone/mobile access'
            },
            'alumni_status': {
                'keywords': ['alumni', 'alumnus', 'graduated', 'former'],
                'column_keywords': ['alumni', 'alumnus', 'graduate', 'former'],
                'type': 'categorical',
                'description': 'Alumni status and tracking'
            },
            'location_state': {
                'keywords': ['delhi', 'haryana', 'uttar pradesh', 'up', 'state', 'location'],
                'column_keywords': ['state', 'location', 'address', 'current'],
                'type': 'text',
                'description': 'State/location queries'
            },
            'location_area': {
                'keywords': ['bawana', 'area', 'locality', 'address', 'neighborhood'],
                'column_keywords': ['area', 'locality', 'address', 'location', 'neighborhood'],
                'type': 'text',
                'description': 'Area/locality queries'
            },
            'sdq_score': {
                'keywords': ['sdq', 'score', 'borderline', 'abnormal', 'normal', 'difficulties'],
                'column_keywords': ['sdq', 'score', 'difficult', 'strength'],
                'type': 'numeric',
                'description': 'SDQ (Strengths & Difficulties Questionnaire) scores'
            },
            'education_level': {
                'keywords': ['education', 'qualification', 'primary', 'secondary', 'graduate', 'class'],
                'column_keywords': ['education', 'qualification', 'class', 'grade', 'level'],
                'type': 'categorical',
                'description': 'Education level and qualification'
            },
            'caregiver': {
                'keywords': ['caregiver', 'guardian', 'relationship', 'parent'],
                'column_keywords': ['caregiver', 'guardian', 'relationship', 'parent'],
                'type': 'categorical',
                'description': 'Caregiver information'
            },
            'income': {
                'keywords': ['income', 'salary', 'monthly income', 'family income', 'earning'],
                'column_keywords': ['income', 'salary', 'earning', 'money'],
                'type': 'categorical',
                'description': 'Family income levels'
            },
            'father_incarceration': {
                'keywords': ['father', 'incarcerated', 'prison', 'jail', 'released'],
                'column_keywords': ['father', 'incarcerat', 'prison', 'jail'],
                'type': 'categorical',
                'description': 'Father incarceration status'
            },
            'academic_results': {
                'keywords': ['result', 'percentage', 'marks', 'class 10', 'class 12', 'exam', 'score'],
                'column_keywords': ['result', 'percentage', 'marks', 'score', 'exam', 'grade'],
                'type': 'numeric',
                'description': 'Academic results and performance'
            }
        }
    
    def match_query_to_pattern(self, query: str) -> List[Dict[str, Any]]:
        """
        Match user query to pattern definitions.
        
        Args:
            query: User's natural language query
            
        Returns:
            List of matched patterns with scores
        """
        query_lower = query.lower()
        matches = []
        
        for pattern_name, pattern_data in self.pattern_definitions.items():
            score = 0
            matched_keywords = []
            
            # Check keyword matches
            for keyword in pattern_data['keywords']:
                if keyword in query_lower:
                    score += 1
                    matched_keywords.append(keyword)
            
            if score > 0:
                matches.append({
                    'pattern_name': pattern_name,
                    'score': score,
                    'matched_keywords': matched_keywords,
                    'column_keywords': pattern_data['column_keywords'],
                    'type': pattern_data['type'],
                    'description': pattern_data['description']
                })
        
        # Sort by score
        matches.sort(key=lambda x: x['score'], reverse=True)
        return matches
    
    def find_matching_columns(
        self,
        column_keywords: List[str],
        available_columns: List[str],
        min_score: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Find columns that match the given keywords.
        
        Args:
            column_keywords: Keywords to search for in column names
            available_columns: List of actual column names from CSV
            min_score: Minimum match score (0-100)
            
        Returns:
            List of matching columns with scores
        """
        matches = []
        
        for col in available_columns:
            col_lower = col.lower()
            score = 0
            matched_terms = []
            
            # Check each keyword
            for keyword in column_keywords:
                keyword_lower = keyword.lower()
                
                # Exact match
                if keyword_lower == col_lower:
                    score += 100
                    matched_terms.append(keyword)
                # Contains match
                elif keyword_lower in col_lower:
                    score += 50
                    matched_terms.append(keyword)
                # Partial word match
                elif any(keyword_lower in word for word in col_lower.split()):
                    score += 30
                    matched_terms.append(keyword)
            
            if score >= min_score:
                matches.append({
                    'column_name': col,
                    'score': score,
                    'matched_terms': matched_terms,
                    'confidence': min(score / 100.0, 1.0)
                })
        
        # Sort by score
        matches.sort(key=lambda x: x['score'], reverse=True)
        return matches
    
    def match_query_to_columns(
        self,
        query: str,
        available_columns: List[str],
        top_k: int = 3
    ) -> Dict[str, Any]:
        """
        Main method: Match query to actual CSV columns dynamically.
        
        Args:
            query: User's natural language query
            available_columns: List of actual column names from CSV
            top_k: Number of top column matches to return
            
        Returns:
            Dictionary with matched patterns and suggested columns
        """
        result = {
            'matched_patterns': [],
            'suggested_columns': [],
            'column_hints': {},
            'confidence': 0.0
        }
        
        # Step 1: Match query to patterns
        pattern_matches = self.match_query_to_pattern(query)
        
        if not pattern_matches:
            return result
        
        # Step 2: For top pattern, find matching columns
        top_pattern = pattern_matches[0]
        result['matched_patterns'].append(top_pattern['pattern_name'])
        
        column_matches = self.find_matching_columns(
            top_pattern['column_keywords'],
            available_columns,
            min_score=30  # Lower threshold for flexibility
        )
        
        # Step 3: Select best column matches
        for match in column_matches[:top_k]:
            result['suggested_columns'].append(match['column_name'])
            
            # Add column hints
            result['column_hints'][match['column_name']] = {
                'type': top_pattern['type'],
                'description': top_pattern['description'],
                'confidence': match['confidence'],
                'matched_terms': match['matched_terms']
            }
        
        # Step 4: Calculate overall confidence
        if column_matches:
            # Confidence based on pattern match + column match
            pattern_confidence = min(top_pattern['score'] / 3.0, 1.0)
            column_confidence = column_matches[0]['confidence']
            result['confidence'] = (pattern_confidence + column_confidence) / 2.0
        
        return result

# Create global instance
dynamic_column_matcher = DynamicColumnMatcher()
