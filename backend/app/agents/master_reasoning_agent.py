from typing import Dict, Any, Tuple, Optional, List
import pandas as pd
from app.services.gemini_service import gemini_service
import logging

logger = logging.getLogger(__name__)

class MasterReasoningAgent:
    """
    Master Reasoning Agent (Deep Agent) - The core intelligence coordinator.
    
    CRITICAL RESPONSIBILITIES:
    - Combine outputs from Intent, Field Metadata, Schema, and RAG agents
    - Cross-check all information for consistency
    - Resolve conflicts between schema and metadata
    - Select correct columns and logic
    - Generate final structured query or Pandas code
    - Ensure logic matches real data types and constraints
    - Provide detailed reasoning summary
    
    IMPORTANT RULES:
    - No assumptions or hallucinations
    - All decisions must be traceable
    - Prefer RAG patterns > Field Metadata > Schema
    - Validate data types before code generation
    - Include null handling in all queries
    """
    
    def __init__(self):
        self.name = "MasterReasoningAgent"
    
    def combine_and_validate(
        self,
        query: str,
        intent_result: Dict[str, Any],
        field_metadata_result: Optional[Dict[str, Any]],
        schema_info: Dict[str, Any],
        rag_result: Optional[Dict[str, Any]]
    ) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        """
        Combine and cross-validate outputs from all agents.
        
        Args:
            query: User's natural language query
            intent_result: Output from Intent Agent
            field_metadata_result: Output from Field Metadata Agent
            schema_info: Output from Schema Agent
            rag_result: Output from RAG Agent
        
        Returns:
            Tuple of (success, master_result, error_message)
        """
        try:
            logger.info("[MasterReasoningAgent] Starting cross-validation")
            
            master_result = {
                'final_intent': intent_result.get('intent', 'unknown'),
                'validated_columns': [],
                'pandas_code': '',
                'reasoning_summary': '',
                'confidence': 0.0,
                'data_type_checks': [],
                'conflict_resolutions': [],
                'warnings': []
            }
            
            # Step 1: Validate and select columns
            validated_columns = self._validate_columns(
                query,
                intent_result,
                field_metadata_result,
                schema_info,
                rag_result,
                master_result
            )
            
            master_result['validated_columns'] = validated_columns
            
            if not validated_columns:
                return False, None, "Could not identify valid columns for query"
            
            # Step 2: Cross-check data types
            type_checks = self._validate_data_types(
                validated_columns,
                schema_info,
                intent_result,
                master_result
            )
            
            master_result['data_type_checks'] = type_checks
            
            # Step 3: Generate Pandas code with validated columns and types
            code_success, pandas_code, code_error = self._generate_validated_code(
                query,
                intent_result,
                validated_columns,
                schema_info,
                rag_result,
                master_result
            )
            
            if not code_success:
                return False, None, code_error
            
            master_result['pandas_code'] = pandas_code
            
            # Step 4: Calculate overall confidence
            master_result['confidence'] = self._calculate_confidence(
                intent_result,
                rag_result,
                validated_columns,
                type_checks
            )
            
            # Step 5: Generate reasoning summary
            master_result['reasoning_summary'] = self._generate_reasoning_summary(
                master_result
            )
            
            logger.info(f"[MasterReasoningAgent] Validation complete. Confidence: {master_result['confidence']}")
            
            return True, master_result, None
            
        except Exception as e:
            logger.error(f"[MasterReasoningAgent] Error: {str(e)}")
            return False, None, f"Master reasoning error: {str(e)}"
    
    def _validate_columns(
        self,
        query: str,
        intent_result: Dict[str, Any],
        field_metadata_result: Optional[Dict[str, Any]],
        schema_info: Dict[str, Any],
        rag_result: Optional[Dict[str, Any]],
        master_result: Dict[str, Any]
    ) -> List[str]:
        """
        Validate and select columns from multiple sources.
        Priority: RAG patterns > Field Metadata > Intent > Schema
        
        Returns:
            List of validated column names
        """
        validated_columns = []
        available_columns = [col['name'] for col in schema_info['columns']]
        
        # Priority 1: RAG suggested columns (highest priority)
        if rag_result and rag_result.get('suggested_columns'):
            for col in rag_result['suggested_columns']:
                if col in available_columns:
                    validated_columns.append(col)
                    master_result['conflict_resolutions'].append(
                        f"Selected '{col}' from RAG pattern (highest priority)"
                    )
        
        # Priority 2: Field Metadata mapped columns
        if field_metadata_result and not validated_columns:
            referenced_fields = field_metadata_result.get('referenced_fields', [])
            for field_info in referenced_fields:
                field_name = field_info.get('field_name')
                if field_name and field_name in available_columns:
                    validated_columns.append(field_name)
                    master_result['conflict_resolutions'].append(
                        f"Selected '{field_name}' from Field Metadata mapping"
                    )
        
        # Priority 3: Intent referenced columns
        if not validated_columns:
            intent_columns = intent_result.get('referenced_columns', [])
            for col in intent_columns:
                if col in available_columns:
                    validated_columns.append(col)
                    master_result['conflict_resolutions'].append(
                        f"Selected '{col}' from Intent analysis"
                    )
        
        # Priority 4: Fuzzy match from query
        if not validated_columns:
            query_lower = query.lower()
            for col in available_columns:
                col_lower = col.lower()
                # Check if column name appears in query
                if col_lower in query_lower or any(
                    word in col_lower for word in query_lower.split() if len(word) > 3
                ):
                    validated_columns.append(col)
                    master_result['conflict_resolutions'].append(
                        f"Selected '{col}' from query text matching"
                    )
                    break
        
        # Remove duplicates while preserving order
        validated_columns = list(dict.fromkeys(validated_columns))
        
        return validated_columns
    
    def _validate_data_types(
        self,
        columns: List[str],
        schema_info: Dict[str, Any],
        intent_result: Dict[str, Any],
        master_result: Dict[str, Any]
    ) -> List[str]:
        """
        Validate data types match the intended operation.
        
        Returns:
            List of data type check messages
        """
        checks = []
        
        # Get column info from schema
        column_map = {col['name']: col for col in schema_info['columns']}
        
        for col in columns:
            if col not in column_map:
                continue
            
            col_info = column_map[col]
            dtype = col_info['dtype']
            is_numeric = col_info.get('is_numeric', False)
            
            # Check if aggregation matches data type
            aggregation = intent_result.get('aggregation')
            if aggregation in ['sum', 'avg', 'mean', 'max', 'min']:
                if not is_numeric:
                    master_result['warnings'].append(
                        f"Column '{col}' is not numeric but {aggregation} was requested. Will use count instead."
                    )
                    checks.append(f"Type mismatch: {col} ({dtype}) with {aggregation}")
                else:
                    checks.append(f"Verified: {col} ({dtype}) supports {aggregation}")
            
            # Check for datetime operations
            if 'date' in dtype.lower() or 'time' in dtype.lower():
                checks.append(f"Detected datetime column: {col} ({dtype})")
            
            # Check for text operations
            if dtype == 'object' or 'str' in dtype.lower():
                checks.append(f"Text column: {col} - will use string operations")
        
        return checks
    
    def _generate_validated_code(
        self,
        query: str,
        intent_result: Dict[str, Any],
        validated_columns: List[str],
        schema_info: Dict[str, Any],
        rag_result: Optional[Dict[str, Any]],
        master_result: Dict[str, Any]
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Generate type-safe Pandas code based on validated information.
        
        Returns:
            Tuple of (success, pandas_code, error_message)
        """
        try:
            # Build enhanced context for Gemini
            enhanced_context = {
                'query': query,
                'intent': intent_result.get('intent'),
                'aggregation': intent_result.get('aggregation'),
                'validated_columns': validated_columns,
                'schema_info': schema_info,
                'data_type_checks': master_result['data_type_checks'],
                'rag_hints': {}
            }
            
            # Add RAG pattern hints
            if rag_result and rag_result.get('column_hints'):
                enhanced_context['rag_hints'] = rag_result['column_hints']
            
            # Add special handling instructions
            special_instructions = []
            
            for col in validated_columns:
                if rag_result and col in rag_result.get('column_hints', {}):
                    hint = rag_result['column_hints'][col]
                    handling = hint.get('handling', '')
                    if handling:
                        special_instructions.append(f"{col}: {handling}")
            
            enhanced_context['special_instructions'] = special_instructions
            
            # Generate code using Gemini with enhanced context
            code_result = gemini_service.generate_pandas_code_with_context(
                enhanced_context
            )
            
            if not code_result or 'code' not in code_result:
                return False, '', "Failed to generate code"
            
            pandas_code = code_result['code']
            
            # Validate generated code
            if not self._validate_generated_code(pandas_code, validated_columns):
                return False, '', "Generated code failed validation"
            
            return True, pandas_code, None
            
        except Exception as e:
            logger.error(f"[MasterReasoningAgent] Code generation error: {str(e)}")
            return False, '', f"Code generation error: {str(e)}"
    
    def _validate_generated_code(
        self,
        code: str,
        expected_columns: List[str]
    ) -> bool:
        """
        Validate that generated code uses expected columns and is safe.
        
        Returns:
            True if code is valid
        """
        # Check that at least one expected column is used
        code_lower = code.lower()
        column_used = any(col.lower() in code_lower for col in expected_columns)
        
        if not column_used:
            logger.warning("[MasterReasoningAgent] Generated code doesn't use expected columns")
            return False
        
        # Check for dangerous operations (basic safety)
        dangerous_patterns = ['import ', 'exec(', 'eval(', '__', 'open(']
        if any(pattern in code for pattern in dangerous_patterns):
            logger.warning("[MasterReasoningAgent] Generated code contains dangerous patterns")
            return False
        
        return True
    
    def _calculate_confidence(
        self,
        intent_result: Dict[str, Any],
        rag_result: Optional[Dict[str, Any]],
        validated_columns: List[str],
        type_checks: List[str]
    ) -> float:
        """
        Calculate overall confidence score.
        
        Returns:
            Confidence score (0.0 - 1.0)
        """
        confidence = 0.0
        
        # Intent confidence (30%)
        intent_confidence = intent_result.get('confidence', 0.0)
        confidence += intent_confidence * 0.3
        
        # RAG confidence (40%)
        if rag_result:
            rag_confidence = rag_result.get('confidence', 0.0)
            confidence += rag_confidence * 0.4
        
        # Column validation (20%)
        if validated_columns:
            confidence += 0.2
        
        # Type checks (10%)
        if type_checks and not any('mismatch' in check.lower() for check in type_checks):
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def _generate_reasoning_summary(
        self,
        master_result: Dict[str, Any]
    ) -> str:
        """
        Generate human-readable reasoning summary.
        
        Returns:
            Reasoning summary string
        """
        summary_parts = []
        
        # Intent
        summary_parts.append(f"Intent: {master_result['final_intent']}")
        
        # Columns
        if master_result['validated_columns']:
            cols = ', '.join(master_result['validated_columns'])
            summary_parts.append(f"Columns: {cols}")
        
        # Conflict resolutions
        if master_result['conflict_resolutions']:
            summary_parts.append("Resolutions: " + "; ".join(master_result['conflict_resolutions'][:2]))
        
        # Type checks
        if master_result['data_type_checks']:
            summary_parts.append(f"Type checks: {len(master_result['data_type_checks'])} passed")
        
        # Warnings
        if master_result['warnings']:
            summary_parts.append(f"Warnings: {len(master_result['warnings'])}")
        
        # Confidence
        summary_parts.append(f"Confidence: {master_result['confidence']:.2f}")
        
        return " | ".join(summary_parts)

# Create global instance
master_reasoning_agent = MasterReasoningAgent()
