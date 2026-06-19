# 🎯 AI Career Assistant

A full-stack AI application built with **FastAPI + LangChain + ChromaDB + MySQL**.
Features resume analysis via RAG, chat history, skill tracking, and goal management.

---

## 🏗️ Tech Stack

| Layer | Technology |
|---|---|
| Web Framework | FastAPI |
| LLM Orchestration | **LangChain** (Loaders, Splitter, Embeddings, Chroma, Retriever, PromptTemplate) |
| LLM Provider | OpenAI (gpt-4o-mini) |
| Vector Database | ChromaDB |
| SQL Database | MySQL + SQLAlchemy |
| Frontend | HTML + CSS + JavaScript + Jinja2 |
| Embeddings | text-embedding-3-small |

---

## 🚀 Quick Start

### 1. Clone & Setup
```bash
git clone <your-repo>
cd ai_career_assistant
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env with your values:
#   OPENAI_API_KEY=sk-...
#   DATABASE_URL=mysql+pymysql://root:password@localhost:3306/career_assistant_db
```

### 3. Create MySQL Database
```sql
-- In MySQL shell:
CREATE DATABASE career_assistant_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
> Tables are auto-created by the app on first run.

### 4. Run the App
```bash
uvicorn main:app --reload --port 8000
```

Open **http://localhost:8000** in your browser.

---

## 📁 Project Structure

```
ai_career_assistant/
├── main.py                  # FastAPI entry point
├── requirements.txt
├── .env                     # Secrets (never commit!)
├── app/
│   ├── config/              # Settings + Database setup
│   ├── models/              # SQLAlchemy DB tables
│   ├── schemas/             # Pydantic request/response models
│   ├── routes/              # FastAPI URL endpoints
│   ├── services/            # Business logic
│   ├── rag/                 # LangChain RAG pipeline ⭐
│   ├── providers/           # LLM abstraction layer
│   ├── memory/              # Conversation + user memory
│   └── utils/               # File + text helpers
├── templates/               # Jinja2 HTML pages
└── static/                  # CSS + JavaScript
```

---

## 🧠 LangChain Components Used

| Component | File | Purpose |
|---|---|---|
| `PyPDFLoader` | `rag/document_processor.py` | Load PDF resumes |
| `TextLoader` | `rag/document_processor.py` | Load TXT resumes |
| `RecursiveCharacterTextSplitter` | `rag/document_processor.py` | Split into chunks |
| `OpenAIEmbeddings` | `rag/vector_store.py` | Text → vectors |
| `Chroma` | `rag/vector_store.py` | Store + search embeddings |
| `VectorStoreRetriever` | `rag/retriever.py` | Semantic search |
| `ChatOpenAI` | `providers/openai_provider.py` | Call OpenAI |
| `ChatPromptTemplate` | `rag/prompt_builder.py` | Build RAG prompts |
| `SystemMessage / HumanMessage / AIMessage` | `rag/prompt_builder.py` | Message types |

---

## 🔄 RAG Pipeline

```
User Question
    ↓
ChromaDB Semantic Search  (find relevant resume chunks)
    ↓
User Memory Load          (skills, goals, profile from MySQL)
    ↓
Conversation History      (last 10 messages from MySQL)
    ↓
LangChain PromptTemplate  (combine all context)
    ↓
OpenAI via ChatOpenAI     (generate response)
    ↓
Save to MySQL             (user msg + AI msg)
    ↓
Return to Frontend
```

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Chat page |
| `GET` | `/dashboard` | Career dashboard |
| `GET` | `/skills` | Skills page |
| `GET` | `/goals` | Goals page |
| `POST` | `/api/resume/upload` | Upload resume |
| `POST` | `/api/chat/message` | Send chat message |
| `POST` | `/api/chat/roadmap` | Generate learning roadmap |
| `POST` | `/api/chat/interview-prep` | Generate interview Q&A |
| `POST` | `/api/chat/career-paths` | Suggest career paths |
| `POST` | `/api/sessions` | Create new chat session |
| `GET` | `/api/sessions` | List user sessions |
| `POST` | `/api/skills` | Add a skill |
| `GET` | `/api/skills` | List skills |
| `POST` | `/api/goals` | Add a career goal |
| `GET` | `/docs` | Swagger API documentation |

---

## 📝 Usage Guide

1. **Upload Resume** — Click "Upload Resume" on the chat page
2. **Chat** — Ask questions about your career, resume, skills
3. **Skills** — View auto-extracted skills or add manually
4. **Goals** — Set career goals and generate AI roadmaps
5. **Dashboard** — Overview of everything + AI quick actions

---

## 🔑 Key Concepts Learned

- **RAG** (Retrieval Augmented Generation): Find relevant chunks → inject into prompt
- **Vector Embeddings**: Text → numbers for semantic similarity search
- **LangChain Retrievers**: Standard interface for document retrieval
- **Prompt Engineering**: Structured prompts with system/human/AI messages
- **Provider Pattern**: Abstraction layer to swap LLMs easily
- **SQLAlchemy ORM**: Python classes as database tables
- **FastAPI Dependency Injection**: `Depends(get_db)` for clean resource management
