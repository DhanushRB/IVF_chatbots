# IVF Chatbot - AI-Powered CSV Analysis

An intelligent chatbot that allows users to upload CSV files and ask natural language questions to analyze their data. Powered by Google's Gemini 2.5 Flash AI model.

## 🌟 Features

- **Natural Language Queries**: Ask questions in plain English about your CSV data
- **Multi-Agent Architecture**: Sophisticated pipeline with 5 specialized agents
- **Intent Detection**: Automatically understands what you're asking
- **Safe Code Execution**: Sandboxed Pandas code execution with security measures
- **Query Suggestions**: Smart suggestions based on your data schema
- **Conversation Context**: Maintains context for follow-up questions
- **Real-time Analysis**: Fast query processing with caching
- **Beautiful UI**: Modern React interface with Tailwind CSS

## 🏗️ Architecture

### Multi-Agent Pipeline

1. **Schema Agent**: Analyzes CSV structure and extracts metadata
2. **Intent Agent**: Understands user queries and detects intent
3. **Code Generation Agent**: Generates safe Pandas code using Gemini
4. **Execution Agent**: Runs code in sandboxed environment
5. **Validation Agent**: Validates results and formats responses

### Tech Stack

**Backend:**
- FastAPI (Python web framework)
- Pandas (Data analysis)
- SQLAlchemy + MySQL (Database)
- Google Gemini 2.5 Flash (LLM)
- RestrictedPython (Code sandboxing)

**Frontend:**
- React + Vite
- Tailwind CSS
- Axios
- Lucide React (Icons)

## 📋 Prerequisites

- Python 3.10+
- Node.js 18+
- MySQL 8.0+
- Google Cloud Service Account (for Gemini API)

## 🚀 Installation

### 1. Clone the Repository

```bash
cd d:/IVF
```

### 2. Database Setup

```bash
# Create MySQL database
mysql -u root -p

# Run the schema script
mysql -u root -p < database_schema.sql
```

### 3. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
# Edit .env file with your database credentials
# The google.json file should already be in the root directory
```

### 4. Frontend Setup

```bash
cd ../frontend

# Install dependencies
npm install
```

## ⚙️ Configuration

### Backend (.env)

The `.env` file in the backend directory contains:

```env
DATABASE_URL=mysql+pymysql://root:@localhost:3306/ivf_chatbot
GOOGLE_CREDENTIALS_PATH=../google.json
GEMINI_MODEL=gemini-2.0-flash-exp
MAX_FILE_SIZE_MB=50
CODE_EXECUTION_TIMEOUT=30
```

Update the `DATABASE_URL` with your MySQL credentials.

### Google Service Account

The `google.json` file in the root directory contains your Google Cloud service account credentials for Gemini API access.

## 🎯 Running the Application

### Start Backend Server

```bash
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at: `http://localhost:8000`

API Documentation: `http://localhost:8000/docs`

### Start Frontend Development Server

```bash
cd frontend
npm run dev
```

The application will be available at: `http://localhost:5173`

## 📖 Usage

1. **Upload CSV File**
   - Drag and drop or click to browse
   - Maximum file size: 50MB
   - Supported format: CSV only

2. **View Data Preview**
   - See file statistics
   - Browse column details
   - Preview first 10 rows

3. **Ask Questions**
   - Switch to "Chat Analysis" tab
   - Type natural language questions
   - Get instant insights from your data

### Example Questions

- "How many records are in this dataset?"
- "What is the average age of patients?"
- "How many patients are over 35 years old?"
- "Show me the success rate by treatment type"
- "What is the median follicle count?"

## 🔒 Security Features

- **Code Sandboxing**: RestrictedPython prevents malicious code execution
- **File Validation**: Checks file type, size, and content
- **SQL Injection Prevention**: Parameterized queries
- **Execution Timeout**: 30-second limit per query
- **Memory Limits**: Prevents resource exhaustion
- **Session Management**: Automatic cleanup after 24 hours

## 📊 Supported Intent Types

1. **Count**: Count records matching criteria
2. **Filter**: Filter data based on conditions
3. **Aggregation**: Sum, average, min, max
4. **Statistical Analysis**: Mean, median, std dev, percentiles
5. **Comparison**: Compare values across groups
6. **Column Lookup**: Retrieve specific column values
7. **Data Quality**: Check for nulls, duplicates
8. **Correlation**: Relationship between columns

## 🗄️ Database Schema

The application uses MySQL with the following tables:

- `user_sessions`: Session management
- `uploaded_files`: File metadata and schema
- `query_logs`: Query history and results
- `feedback`: User feedback on queries

## 🛠️ API Endpoints

### Session Management
- `POST /api/session/` - Create new session
- `GET /api/session/{session_id}` - Get session info
- `DELETE /api/session/{session_id}` - Delete session

### File Upload
- `POST /api/upload/` - Upload CSV file
- `DELETE /api/upload/{file_id}` - Delete file

### Chat
- `POST /api/chat/` - Process query
- `GET /api/chat/suggestions/{file_id}` - Get query suggestions

### History
- `GET /api/history/{session_id}` - Get query history
- `POST /api/history/feedback` - Submit feedback

## 🧪 Testing

### Test with Sample CSV

Create a sample CSV file (`test_data.csv`):

```csv
patient_id,age,treatment_type,follicle_count,success
1,32,IVF,12,True
2,38,ICSI,8,False
3,29,IVF,15,True
4,41,ICSI,6,False
5,35,IVF,10,True
```

Upload this file and try these questions:
- "How many patients are in the dataset?"
- "What is the average age?"
- "How many successful treatments were there?"
- "What is the success rate for IVF vs ICSI?"

## 🐛 Troubleshooting

### Backend Issues

**Database Connection Error:**
```bash
# Check MySQL is running
mysql -u root -p

# Verify database exists
SHOW DATABASES;
```

**Gemini API Error:**
- Verify `google.json` is in the correct location
- Check service account has Generative Language API enabled

### Frontend Issues

**CORS Error:**
- Ensure backend is running on port 8000
- Check CORS_ORIGINS in backend `.env`

**Module Not Found:**
```bash
cd frontend
npm install
```

## 📝 Development

### Adding New Intent Types

1. Update `intent_agent.py` supported_intents list
2. Add intent handling in `code_generation_agent.py`
3. Update validation logic in `validation_agent.py`

### Customizing Prompts

Edit prompt templates in `gemini_service.py`:
- `detect_intent()` - Intent detection prompt
- `generate_pandas_code()` - Code generation prompt
- `format_response()` - Response formatting prompt

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is for educational and research purposes.

## 🙏 Acknowledgments

- Google Gemini AI for natural language understanding
- FastAPI for the excellent web framework
- Pandas for powerful data analysis capabilities
- React and Tailwind CSS for the beautiful UI

## 📧 Support

For issues and questions, please create an issue in the repository.

---

**Built with ❤️ using Gemini 2.5 Flash**
