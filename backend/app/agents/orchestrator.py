from typing import Dict, Any, Tuple, Optional, List
from sqlalchemy.orm import Session
from app.agents.schema_agent import schema_agent
from app.agents.intent_agent import intent_agent
from app.agents.mapping_agent import mapping_agent
from app.agents.field_metadata_agent import field_metadata_agent
from app.agents.rag_agent import rag_agent
from app.agents.master_reasoning_agent import master_reasoning_agent
from app.agents.code_generation_agent import code_generation_agent
from app.agents.execution_agent import execution_agent
from app.agents.validation_agent import validation_agent
from app.services.gemini_service import gemini_service
import logging

logger = logging.getLogger(__name__)

class AgentOrchestrator:
    """
    Deep Multi-Agent Data Intelligence System Orchestrator.
    
    Coordinates 6 specialized agents:
    1. Intent Agent - Detects query intent and confidence
    2. Field Metadata Agent - Fetches external API metadata (optional)
    3. Schema Analysis Agent - Analyzes CSV structure and types
    4. RAG File Reading Agent - Matches patterns from rag_query_IVF.sql
    5. Master Reasoning Agent - Cross-validates and generates code
    6. Execution & Validation Agent - Executes and validates results
    
    CRITICAL PRINCIPLES:
    - Each agent works independently
    - No assumptions or hallucinations
    - Use schema, metadata, and real data only
    - Accuracy over speed
    - Final answers based on actual dataset values
    """
    
    def __init__(self):
        self.name = "AgentOrchestrator"
        self.agents = {
            "schema": schema_agent,
            "intent": intent_agent,
            "field_metadata": field_metadata_agent,
            "rag": rag_agent,
            "master_reasoning": master_reasoning_agent,
            "mapping": mapping_agent,
            "code_generation": code_generation_agent,
            "execution": execution_agent,
            "validation": validation_agent
        }
    
    def process_query(
        self,
        query: str,
        file_id: str,
        session_id: str,
        db: Session,
        context: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        Process user query through the complete 6-agent pipeline.
        
        Pipeline Steps:
        1. File Upload (handled by upload endpoint)
        2. Schema Analysis (cached from upload)
        3. User Query Input (this method)
        4. Parallel Agent Execution:
           - Intent Agent
           - Field Metadata Agent (if API available)
           - RAG Agent (pattern matching)
        5. Master Reasoning Agent (combines all outputs)
        6. Code Execution
        7. Validation & Formatting
        
        Args:
            query: User's natural language question
            file_id: File identifier
            session_id: Session identifier
            db: Database session
            context: Previous conversation context
        
        Returns:
            Complete response with answer, metadata, and any errors
        """
        response = {
            "success": False,
            "answer": None,
            "intent": None,
            "confidence": 0.0,
            "pandas_code": None,
            "execution_time_ms": 0,
            "error": None,
            "clarification_needed": False,
            "clarification_message": None,
            "suggestions": [],
            "agent_trace": {}  # For debugging
        }
        
        try:
            logger.info(f"\n[Orchestrator] ===== 6-Agent Pipeline Started =====")
            logger.info(f"[Orchestrator] Query: {query}")
            logger.info(f"[Orchestrator] File ID: {file_id}")
            
            # STEP 1: Get schema information (from cache or analyze)
            logger.info(f"\n[Orchestrator] AGENT 3: Schema Analysis")
            from app.services.pandas_service import pandas_service
            df = pandas_service.get_dataframe(file_id)
            if df is None:
                # Attempt to reload from disk if in database
                from app.models.models import UploadedFile
                file_record = db.query(UploadedFile).filter(UploadedFile.file_id == file_id).first()
                if file_record and file_record.file_path:
                    success, df, error = pandas_service.read_file(file_record.file_path, file_id)
                    if not success:
                        response["error"] = f"Failed to reload file: {error}"
                        return response
                else:
                    response["error"] = "File not found. Please upload a CSV file first."
                    return response
            
            schema_info = pandas_service.analyze_schema(df)
            logger.info(f"[Orchestrator] Schema: {schema_info['row_count']} rows, {schema_info['column_count']} columns")
            response["agent_trace"]["schema"] = "success"
            
            # STEP 2: Intent Detection
            logger.info(f"\n[Orchestrator] AGENT 1: Intent Detection")
            
            # Use Intent Agent's analyze_query method (returns tuple)
            intent_success, intent_result, intent_error = intent_agent.analyze_query(query, schema_info)
            
            if not intent_success or not intent_result:
                logger.warning(f"[Orchestrator] Intent detection failed: {intent_error}")
                intent_result = {"intent": "unknown", "confidence": 0.0}
            
            response["intent"] = intent_result.get("intent", "unknown")
            response["confidence"] = intent_result.get("confidence", 0.0)
            response["agent_trace"]["intent"] = "success" if intent_success else "failed"
            logger.info(f"[Orchestrator] Intent: {response['intent']}, Confidence: {response['confidence']}")
            
            # Check if clarification is needed from intent
            if intent_result.get("clarification_needed", False):
                response["clarification_needed"] = True
                response["clarification_message"] = intent_result.get("clarification_message", "Could you please clarify your question?")
                logger.info(f"[Orchestrator] Clarification needed: {response['clarification_message']}")
                return response
            
            # STEP 3: Field Metadata Agent (optional, runs in parallel conceptually)
            logger.info(f"\n[Orchestrator] AGENT 2: Field Metadata")
            field_metadata_success, field_metadata_result, field_metadata_error = field_metadata_agent.fetch_field_metadata()
            
            if field_metadata_success:
                logger.info(f"[Orchestrator] Field Metadata: {field_metadata_result.get('mode', 'unknown')} mode")
                response["agent_trace"]["field_metadata"] = "success"
                
                # Analyze fields if metadata available
                if field_metadata_result.get('mode') == 'api':
                    field_analysis = field_metadata_agent.analyze_fields(
                        query,
                        field_metadata_result,
                        [col['name'] for col in schema_info['columns']]
                    )
                else:
                    field_analysis = None
            else:
                logger.warning(f"[Orchestrator] Field Metadata error: {field_metadata_error}")
                field_metadata_result = None
                field_analysis = None
                response["agent_trace"]["field_metadata"] = "failed"
            
            # STEP 4: RAG Agent (pattern matching)
            logger.info(f"\n[Orchestrator] AGENT 4: RAG Pattern Matching")
            rag_success, rag_result, rag_error = rag_agent.analyze_query(
                query, file_id, schema_info
            )
            
            if rag_success and rag_result:
                logger.info(f"[Orchestrator] RAG Patterns: {', '.join(rag_result.get('relevant_patterns', []))}")
                logger.info(f"[Orchestrator] RAG Suggested Columns: {', '.join(rag_result.get('suggested_columns', []))}")
                response["agent_trace"]["rag"] = "success"
            else:
                logger.warning(f"[Orchestrator] RAG error: {rag_error}")
                rag_result = None
                response["agent_trace"]["rag"] = "failed"
            
            # STEP 5: Master Reasoning Agent (Deep Agent)
            logger.info(f"\n[Orchestrator] AGENT 5: Master Reasoning (Deep Agent)")
            master_success, master_result, master_error = master_reasoning_agent.combine_and_validate(
                query,
                intent_result,
                field_analysis,
                schema_info,
                rag_result
            )
            
            if not master_success:
                response["error"] = master_error
                response["agent_trace"]["master_reasoning"] = "failed"
                logger.error(f"[Orchestrator] Master Reasoning failed: {master_error}")
                return response
            
            logger.info(f"[Orchestrator] Master Reasoning: {master_result['reasoning_summary']}")
            logger.info(f"[Orchestrator] Validated Columns: {', '.join(master_result['validated_columns'])}")
            response["agent_trace"]["master_reasoning"] = "success"
            
            # Get generated code from master agent
            pandas_code = master_result.get("pandas_code", "")
            if not pandas_code:
                response["error"] = "Failed to generate analysis code."
                return response
            
            # Security: Validate generated code
            from app.core.security import validate_pandas_code
            is_valid, validation_error = validate_pandas_code(pandas_code)
            if not is_valid:
                response["error"] = f"Generated code failed validation: {validation_error}"
                return response
            
            # Ensure result variable is assigned (safety wrap)
            if 'result =' not in pandas_code:
                pandas_code = f"result = {pandas_code}"
            
            response["pandas_code"] = pandas_code
            
            # STEP 6: Execute code
            logger.info(f"\n[Orchestrator] AGENT 6: Code Execution")
            exec_success, exec_result, exec_error, exec_time = execution_agent.execute(
                file_id, pandas_code
            )
            
            response["execution_time_ms"] = exec_time
            
            if not exec_success:
                response["error"] = exec_error
                response["agent_trace"]["execution"] = "failed"
                logger.error(f"[Orchestrator] Execution failed: {exec_error}")
                return response
            
            response["agent_trace"]["execution"] = "success"
            
            # STEP 7: Validate and format response
            logger.info(f"\n[Orchestrator] AGENT 6: Validation & Formatting")
            valid_success, formatted_response, valid_error = validation_agent.validate_and_format(
                exec_result, response["intent"], query, schema_info
            )
            
            if not valid_success:
                response["error"] = valid_error
                response["agent_trace"]["validation"] = "failed"
                logger.error(f"[Orchestrator] Validation failed: {valid_error}")
                return response
            
            response["agent_trace"]["validation"] = "success"
            response["success"] = True
            response["answer"] = formatted_response
            response["confidence"] = master_result.get("confidence", 0.0)
            
            logger.info(f"[Orchestrator] ===== 6-Agent Pipeline Complete =====")
            logger.info(f"[Orchestrator] Success: True")
            logger.info(f"[Orchestrator] Answer length: {len(formatted_response)} chars")
            logger.info(f"[Orchestrator] Confidence: {response['confidence']:.2f}")
            logger.info(f"[Orchestrator] Total execution time: {exec_time} ms\n")
            
            # Generate follow-up suggestions (wrapped to prevent failure)
            try:
                response["suggestions"] = self._generate_suggestions(
                    query, intent_result["intent"], schema_info
                )
            except Exception as e:
                logger.error(f"Error generating suggestions: {str(e)}")
                response["suggestions"] = []
            
            return response
            
        except Exception as e:
            logger.error(f"[Orchestrator] Pipeline error: {str(e)}", exc_info=True)
            response["error"] = f"Pipeline error: {str(e)}"
            return response
    
    def _generate_suggestions(
        self,
        query: str,
        intent: str,
        schema_info: Dict[str, Any]
    ) -> List[str]:
        """
        Generate follow-up query suggestions.
        
        Args:
            query: Original query
            intent: Detected intent
            schema_info: CSV schema information
        
        Returns:
            List of suggested follow-up queries
        """
        suggestions = []
        
        # Intent-based suggestions
        if intent == "count":
            suggestions.append("What is the average value?")
            suggestions.append("Show me the distribution")
        elif intent == "filter":
            suggestions.append("What is the average of these filtered results?")
            suggestions.append("How does this compare to the total?")
        elif intent == "aggregation":
            suggestions.append("Show me the breakdown by category")
            suggestions.append("What is the median value?")
        
        # Limit to 3 suggestions
        return suggestions[:3]
    
    def analyze_file(self, file_path: str, file_id: str) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        """
        Analyze uploaded CSV or Excel file and extract schema.
        
        Args:
            file_path: Path to file
            file_id: File identifier
        
        Returns:
            Tuple of (success, schema_info, error_message)
        """
        return schema_agent.analyze(file_path, file_id)
    
    def get_query_suggestions(self, file_id: str, db: Session) -> List[str]:
        """
        Get query suggestions for a file.
        
        Args:
            file_id: File identifier
        
        Returns:
            List of suggested queries
        """
        from app.services.pandas_service import pandas_service
        df = pandas_service.get_dataframe(file_id)
        if df is None:
            # Attempt to reload from disk
            from app.models.models import UploadedFile
            file_record = db.query(UploadedFile).filter(UploadedFile.file_id == file_id).first()
            if file_record and file_record.file_path:
                success, df, error = pandas_service.read_file(file_record.file_path, file_id)
                if not success:
                    return []
            else:
                return []
        
        schema_info = pandas_service.analyze_schema(df)
        return gemini_service.generate_query_suggestions(schema_info)

# Create global instance
orchestrator = AgentOrchestrator()

