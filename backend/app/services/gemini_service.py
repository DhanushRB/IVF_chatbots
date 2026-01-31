import google.generativeai as genai
from google.oauth2 import service_account
import json
import os
import time
import random
from typing import Dict, Any, Optional
from app.core.config import settings

class GeminiService:
    def __init__(self):
        """Initialize Gemini API client with service account credentials."""
        self.credentials_path = settings.GOOGLE_CREDENTIALS_PATH
        self.model_name = settings.GEMINI_MODEL
        self._configure_api()
        
    def _configure_api(self):
        """Configure Gemini API with credentials."""
        try:
            # Load service account credentials
            credentials = service_account.Credentials.from_service_account_file(
                self.credentials_path,
                scopes=['https://www.googleapis.com/auth/generative-language']
            )
            
            # Configure genai with credentials
            genai.configure(credentials=credentials)
            
            # Initialize model
            self.model = genai.GenerativeModel(self.model_name)
            
        except Exception as e:
            print(f"Error configuring Gemini API: {str(e)}")
            raise
    
    def generate_content(self, prompt: str, temperature: float = 0.7, max_retries: int = 10) -> str:
        """
        Generate content using Gemini model with robust exponential backoff.
        
        Args:
            prompt: Input prompt
            temperature: Sampling temperature (0.0 to 1.0)
            max_retries: Maximum number of retries for rate limits
        
        Returns:
            Generated text response
        """
        for attempt in range(max_retries + 1):
            try:
                generation_config = {
                    "temperature": temperature,
                    "top_p": 0.95,
                    "top_k": 40,
                    "max_output_tokens": 2048,
                }
                
                response = self.model.generate_content(
                    prompt,
                    generation_config=generation_config
                )
                
                return response.text
                
            except Exception as e:
                error_msg = str(e)
                if "429" in error_msg and attempt < max_retries:
                    # Exponential backoff: 2, 4, 8, 16, 32... max 60s
                    wait_time = min(60, (2 ** (attempt + 1)) + random.uniform(0, 1))
                    print(f"Rate limit hit (429). Retrying in {wait_time:.2f}s... (Attempt {attempt + 1}/{max_retries})")
                    time.sleep(wait_time)
                    continue
                
                print(f"Error generating content: {error_msg}")
                raise
    
    def detect_intent(self, query: str, schema_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Detect user intent from natural language query.
        
        Args:
            query: User's natural language question
            schema_info: CSV schema information
        
        Returns:
            Intent detection result as JSON
        """
        prompt = f"""You are an intent detection agent for a CSV analysis chatbot.

User Query: "{query}"

Available CSV Schema:
- Columns: {', '.join([col['name'] for col in schema_info['columns']])}
- Numeric Columns: {', '.join(schema_info.get('numeric_columns', []))}
- Categorical Columns: {', '.join(schema_info.get('categorical_columns', []))}
- Date Columns: {', '.join(schema_info.get('date_columns', []))}

Supported Intents:
- count: Count records
- filter: Filter data based on conditions
- aggregation: Sum, average, min, max
- statistical_analysis: Mean, median, std dev, percentiles
- comparison: Compare values across groups
- column_lookup: Retrieve specific column values
- data_quality: Check for nulls, duplicates
- correlation: Relationship between columns

Analyze the query and return a JSON response with:
{{
  "intent": "intent_type",
  "entities": {{
    "column": "column_name",
    "operator": "operator",
    "value": "value"
  }},
  "confidence": 0.95,
  "clarification_needed": false,
  "clarification_message": null
}}

Return ONLY valid JSON, no additional text.
"""
        
        response = self.generate_content(prompt, temperature=0.3)
        
        try:
            # Extract JSON from response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            json_str = response[json_start:json_end]
            return json.loads(json_str)
        except Exception as e:
            return {
                "intent": "unknown",
                "entities": {},
                "confidence": 0.0,
                "clarification_needed": True,
                "clarification_message": "Could not understand the query. Please rephrase."
            }
    
    def analyze_query_pipeline(self, query: str, schema_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Consolidated method to detect intent and generate Pandas code in a single call.
        Enhanced with type safety and error handling.
        
        Args:
            query: User's natural language question
            schema_info: CSV schema information
            
        Returns:
            JSON containing BOTH intent and pandas_code
        """
        # Build detailed column information with types
        column_details = []
        for col in schema_info['columns']:
            col_detail = f"{col['name']} (type: {col['dtype']}, nullable: {col.get('nullable', False)})"
            column_details.append(col_detail)
        
        prompt = f"""You are an expert Data Analyst and Pandas programmer with strong focus on type safety.
        
        User Query: "{query}"
        
        CSV Schema context:
        - Total Rows: {schema_info['row_count']}
        - Columns with Types:
{chr(10).join(f"  • {detail}" for detail in column_details)}
        
        - Numeric Columns: {', '.join(schema_info.get('numeric_columns', []))}
        - Categorical Columns: {', '.join(schema_info.get('categorical_columns', []))}
        - Date Columns: {', '.join(schema_info.get('date_columns', []))}

        Analyze the query and provide the intent AND the Pandas code to execute.
        The DataFrame is already loaded as 'df'.
        
        Supported Intents: count, filter, aggregation, statistical_analysis, comparison, column_lookup, data_quality, correlation, visualization.

        CRITICAL TYPE SAFETY RULES:
        1. ALWAYS check column data types before operations
        2. For datetime columns:
           - Use pd.to_datetime() if needed
           - Calculate age from birthdate: (pd.Timestamp.now() - pd.to_datetime(df['birthdate'])).dt.days // 365
           - For date comparisons, convert both sides to datetime
        3. For numeric operations:
           - Use pd.to_numeric(df['column'], errors='coerce') to safely convert
           - Handle NaN values with .dropna() or .fillna()
        4. For string operations:
           - Use .astype(str) to ensure string type
           - Use .str accessor for string methods
        5. NEVER compare datetime with int/float directly
        6. Wrap operations in try-except is NOT allowed - prevent errors instead

        EXAMPLE TYPE-SAFE PATTERNS:
        
        # BAD: df['Age'] < 18  (if Age is datetime)
        # GOOD: Calculate age from datetime
        if 'Age' column is datetime:
            age_years = ((pd.Timestamp.now() - pd.to_datetime(df['Age'])).dt.days // 365)
            result = len(df[age_years < 18])
        
        # BAD: df['salary'].mean()  (if salary is string)
        # GOOD: Convert to numeric first
        result = pd.to_numeric(df['salary'], errors='coerce').mean()
        
        # BAD: df[df['date'] > '2020-01-01']  (type mismatch)
        # GOOD: Ensure both are datetime
        result = df[pd.to_datetime(df['date']) > pd.to_datetime('2020-01-01')]

        Return ONLY a JSON response in this exact format:
        {{
          "intent": "intent_type",
          "confidence": 0.95,
          "entities": {{
            "column": "column_name",
            "operator": "operator",
            "value": "value"
          }},
          "pandas_code": "result = df[df['col'] > val].count()",
          "explanation": "Brief explanation of what the code does and any type conversions applied",
          "clarification_needed": false
        }}

        Rules:
        1. Store final result in a variable named 'result'.
        2. Use ONLY Pandas/NumPy. No imports or system calls.
        3. Handle potential missing data with dropna() where appropriate.
        4. If the query is ambiguous, set clarification_needed to true.
        5. ALWAYS validate data types before operations.
        6. Include type conversions in your code when needed.
        """
        
        response = self.generate_content(prompt, temperature=0.2)
        
        try:
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            json_str = response[json_start:json_end]
            return json.loads(json_str)
        except Exception as e:
            return {
                "intent": "unknown",
                "confidence": 0.0,
                "entities": {},
                "pandas_code": "",
                "explanation": "Failed to analyze query",
                "clarification_needed": True
            }

    def generate_pandas_code(self, query: str, intent_result: Dict[str, Any], schema_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate Pandas code based on intent and schema.
        
        Args:
            query: User's natural language question
            intent_result: Intent detection result
            schema_info: CSV schema information
        
        Returns:
            Code generation result with Pandas code
        """
        prompt = f"""You are a Pandas code generation agent.

User Query: "{query}"

Intent: {intent_result['intent']}
Entities: {json.dumps(intent_result['entities'])}

CSV Schema:
{json.dumps(schema_info, indent=2)}

Generate safe Pandas code to answer the query. The DataFrame is available as 'df'.

Rules:
1. Use ONLY Pandas and NumPy operations
2. NO file I/O, imports, or system calls
3. Store the final result in a variable called 'result'
4. Keep code simple and efficient
5. Handle potential errors (missing columns, type mismatches)

Return a JSON response:
{{
  "pandas_code": "result = df[df['age'] > 35].shape[0]",
  "explanation": "Filtering patients where age > 35 and counting rows",
  "confidence": 0.95,
  "variables_used": ["df", "result"],
  "columns_accessed": ["age"]
}}

Return ONLY valid JSON, no additional text.
"""
        
        response = self.generate_content(prompt, temperature=0.2)
        
        try:
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            json_str = response[json_start:json_end]
            return json.loads(json_str)
        except Exception as e:
            return {
                "pandas_code": "",
                "explanation": "Failed to generate code",
                "confidence": 0.0,
                "variables_used": [],
                "columns_accessed": []
            }
    
    def format_response(self, query: str, result: Any, intent: str) -> str:
        """
        Format the final response in natural language.
        
        Args:
            query: Original user query
            result: Execution result
            intent: Detected intent
        
        Returns:
            Human-readable response
        """
        prompt = f"""You are a response formatting agent.

User Query: "{query}"
Intent: {intent}
Result: {result}

Format this result into a clear, concise, natural language response.
Be specific and include the actual numbers/values from the result.

Return ONLY the formatted response text, no JSON.
"""
        
        return self.generate_content(prompt, temperature=0.5)
    
    def generate_query_suggestions(self, schema_info: Dict[str, Any]) -> list[str]:
        """
        Generate query suggestions based on CSV schema.
        
        Args:
            schema_info: CSV schema information
        
        Returns:
            List of suggested queries
        """
        prompt = f"""You are a query suggestion agent.

CSV Schema:
- Total Rows: {schema_info['row_count']}
- Columns: {', '.join([col['name'] for col in schema_info['columns']])}
- Numeric Columns: {', '.join(schema_info.get('numeric_columns', []))}
- Categorical Columns: {', '.join(schema_info.get('categorical_columns', []))}

Generate 5 useful questions a user might ask about this dataset.
Make them specific to the actual columns available.

Return as a JSON array of strings:
["Question 1", "Question 2", "Question 3", "Question 4", "Question 5"]

Return ONLY valid JSON array, no additional text.
"""
        
        response = self.generate_content(prompt, temperature=0.7)
        
        try:
            json_start = response.find('[')
            json_end = response.rfind(']') + 1
            json_str = response[json_start:json_end]
            return json.loads(json_str)
        except Exception as e:
            return [
                "How many records are in this dataset?",
                "What are the column names?",
                "Show me summary statistics",
            ]

    def map_query_to_columns(
        self,
        query: str,
        available_columns: list[str],
        intent_result: Dict[str, Any]
    ) -> list[Dict[str, Any]]:
        """
        Use Gemini to intelligently map query terms to dataset columns.
        
        Args:
            query: User's natural language question
            available_columns: List of available column names
            intent_result: Intent detection result
        
        Returns:
            List of mapping dictionaries
        """
        prompt = f"""You are a field mapping agent for a data analysis system.

User Query: "{query}"
Intent: {intent_result.get('intent', 'unknown')}

Available Columns in Dataset:
{', '.join(available_columns)}

Your task is to identify which columns from the dataset the user is referring to in their query.

Return a JSON array of mappings in this format:
[
  {{
    "query_term": "the term from user's query",
    "column_name": "actual_column_name",
    "confidence": 0.95,
    "method": "ai_mapping"
  }}
]

Rules:
1. Only map to columns that actually exist in the available columns list
2. Confidence should be between 0.0 and 1.0
3. If no clear mapping exists, return an empty array []
4. Consider synonyms and variations (e.g., "salary" might map to "annual_income")

Return ONLY valid JSON array, no additional text.
"""
        
        response = self.generate_content(prompt, temperature=0.3)
        
        try:
            json_start = response.find('[')
            json_end = response.rfind(']') + 1
            if json_start == -1 or json_end == 0:
                return []
            json_str = response[json_start:json_end]
            return json.loads(json_str)
        except Exception as e:
            print(f"Error parsing field mapping response: {str(e)}")
            return []
    
    def generate_pandas_code_with_context(
        self,
        enhanced_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate Pandas code with enhanced context from Master Reasoning Agent.
        
        Args:
            enhanced_context: Dictionary containing:
                - query: User query
                - intent: Detected intent
                - aggregation: Aggregation function
                - validated_columns: List of validated column names
                - schema_info: Schema information
                - data_type_checks: List of type check messages
                - rag_hints: RAG pattern hints
        
        Returns:
            Dictionary with generated code
        """
        query = enhanced_context.get('query', '')
        intent = enhanced_context.get('intent', 'unknown')
        validated_columns = enhanced_context.get('validated_columns', [])
        special_instructions = enhanced_context.get('special_instructions', [])
        rag_hints = enhanced_context.get('rag_hints', {})
        
        # Build column type information
        column_types = {}
        for col in enhanced_context.get('schema_info', {}).get('columns', []):
            if col['name'] in validated_columns:
                column_types[col['name']] = col['dtype']
        
        prompt = f"""You are an expert Pandas code generator with strict type safety.

User Query: "{query}"
Intent: {intent}
Aggregation: {enhanced_context.get('aggregation', 'none')}

Validated Columns to Use: {', '.join(validated_columns)}

Column Types:
{chr(10).join(f"  • {col}: {dtype}" for col, dtype in column_types.items())}

Special Handling Instructions:
{chr(10).join(f"  • {instr}" for instr in special_instructions) if special_instructions else "  • None"}

RAG Pattern Hints:
{json.dumps(rag_hints, indent=2) if rag_hints else "None"}

CRITICAL DATA TYPE HANDLING RULES:

1. **BOOLEAN COLUMNS** (dtype: bool):
   ✅ CORRECT: df[df['column_name'] == True]
   ✅ CORRECT: df[df['column_name']]  (shorthand for == True)
   ✅ CORRECT: df[df['column_name'] == False]
   ❌ WRONG: df[df['column_name'] == '1']  (string comparison - returns 0!)
   ❌ WRONG: df[df['column_name'] == 1]    (int comparison - may fail!)
   
   Example: For "Smart Phone" (bool), use:
   result = df[df['Smart Phone'] == True].shape[0]  # ✅
   NOT: df[df['Smart Phone'] == '1'].shape[0]       # ❌

2. **NUMERIC COLUMNS** (dtype: int64, float64):
   ✅ CORRECT: df[df['column_name'] == 1]
   ✅ CORRECT: df[df['column_name'] > threshold]
   ❌ WRONG: df[df['column_name'] == '1']  (string comparison!)

3. **STRING/OBJECT COLUMNS** (dtype: object):
   ✅ CORRECT: df[df['column_name'] == 'value']
   ✅ CORRECT: df[df['column_name'].str.contains('pattern', na=False)]
   ✅ CORRECT: df[df['column_name'].isin(['val1', 'val2'])]

4. **DATETIME COLUMNS** (dtype: datetime64):
   ✅ CORRECT: df[df['column_name'].dt.year == 2024]
   ✅ CORRECT: pd.to_datetime(df['column_name'])

5. **NULL HANDLING**:
   - Always use na=False in .str.contains()
   - Use .isnull() or .notna() for null checks
   - Example: df[df['column'].isnull()].shape[0]

6. **SPELLING VARIATIONS** (CRITICAL):
   - Use partial, case-insensitive matching for common terms
   - Common variations to handle:
     * Aadhaar/Aadhar (government ID)
     * Government/Govt/Govt.
     * Mobile/Phone
   - Example: Use 'aadh' instead of exact 'Aadhaar'
   - Always use case=False for text searches
   
   ✅ CORRECT: df[col].str.contains('aadh', na=False, case=False)
   ❌ WRONG: df[col].str.contains('Aadhaar', na=False)  # Misses 'Aadhar'

GENERAL RULES:
1. Use ONLY the validated columns listed above
2. Follow special handling instructions exactly
3. Apply RAG pattern hints for correct data handling
4. Ensure type-safe operations (match column dtype!)
5. Handle NULL values appropriately
6. Store result in variable named 'result'
7. Use ONLY Pandas/NumPy - no imports or system calls

EXAMPLES:

For boolean column:
result = df[df['Smart Phone'] == True].shape[0]

For groupby count (NO column needed):
result = df.groupby(['Year', 'Gender']).size().reset_index(name='count')
# OR for simple count:
result = df.groupby('column').size()

For semicolon-separated values (format: ;Value1;Value2;Value3;):
# Use simple partial match, no need for delimiters
result = df[df['column'].str.contains('value', na=False, case=False)].shape[0]

For spelling variations (Aadhaar/Aadhar in semicolon list):
# Data format: ;Aadhar Card;Bank Account;Voter ID;
result = df[~df['column'].str.contains('aadh', na=False, case=False)].shape[0]

For temporal queries:
result = df[df['date_column'].dt.year == 2023].shape[0]

For counting nulls:
result = df[df['column'].isnull()].shape[0]

Return ONLY a JSON response:
{{
  "code": "result = df[...].shape[0]",
  "explanation": "Brief explanation"
}}

Return ONLY valid JSON, no additional text."""

        response = self.generate_content(prompt, temperature=0.2)
        
        try:
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            json_str = response[json_start:json_end]
            return json.loads(json_str)
        except Exception as e:
            return {
                "code": "",
                "explanation": "Failed to generate code"
            }


# Create global instance
gemini_service = GeminiService()

