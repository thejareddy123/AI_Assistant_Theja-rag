# ==============================================================
# app/rag/document_processor.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   This is Step 1 of the RAG pipeline: Load → Split → Prepare
#
#   RAG PIPELINE OVERVIEW:
#   ┌─────────────────────────────────────────────────────────┐
#   │  Upload PDF/TXT                                         │
#   │       ↓                                                 │
#   │  [THIS FILE] Load document with LangChain Loaders       │
#   │       ↓                                                 │
#   │  [THIS FILE] Split into chunks (RecursiveTextSplitter)  │
#   │       ↓                                                 │
#   │  vector_store.py → Embed chunks → Store in ChromaDB    │
#   │       ↓                                                 │
#   │  retriever.py → Find relevant chunks for each query    │
#   │       ↓                                                 │
#   │  prompt_builder.py → Build prompt with context         │
#   │       ↓                                                 │
#   │  OpenAI LLM → Generate answer                          │
#   └─────────────────────────────────────────────────────────┘
#
# LANGCHAIN CONCEPTS USED:
#   - PyPDFLoader: Reads PDF files into LangChain Document objects
#   - TextLoader: Reads .txt files into LangChain Document objects
#   - RecursiveCharacterTextSplitter: Splits long text into chunks
#   - Document: LangChain's container for text + metadata
# ==============================================================

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document
from pathlib import Path
from typing import List
from loguru import logger

from app.config.settings import settings


def load_document(file_path: str) -> List[Document]:
    """
    Loads a document (PDF or TXT) using LangChain's document loaders.
    
    WHAT IS A LangChain Document?
        A Document object has two parts:
        1. page_content: The actual text
        2. metadata: Extra info (source file, page number, etc.)
        
        Example:
            Document(
                page_content="John Doe\nSoftware Engineer with 5 years...",
                metadata={"source": "uploads/resume.pdf", "page": 0}
            )
    
    WHY USE LangChain LOADERS instead of just open(file)?
        - PyPDFLoader handles complex PDF structures
        - Automatically extracts text page by page
        - Adds metadata (page numbers) automatically
        - Consistent interface for all file types
    
    Args:
        file_path: Path to the uploaded file
        
    Returns:
        List of Document objects (one per page for PDF)
    """
    path = Path(file_path)
    file_extension = path.suffix.lower()
    
    logger.info(f"Loading document: {file_path} (type: {file_extension})")
    
    try:
        if file_extension == ".pdf":
            # PyPDFLoader reads each PDF page as a separate Document
            # This is great because it preserves page structure
            loader = PyPDFLoader(file_path)
            documents = loader.load()
            logger.info(f"Loaded PDF with {len(documents)} pages")
            
        elif file_extension == ".txt":
            # TextLoader reads entire file as ONE Document
            # encoding='utf-8' handles international characters
            loader = TextLoader(file_path, encoding='utf-8')
            documents = loader.load()
            logger.info(f"Loaded TXT file with {len(documents)} document(s)")
            
        elif file_extension == ".docx":
            # Docx2txtLoader converts .docx to plain text
            try:
                from langchain_community.document_loaders import Docx2txtLoader
                loader = Docx2txtLoader(file_path)
                documents = loader.load()
                logger.info(f"Loaded DOCX file with {len(documents)} document(s)")
            except ImportError:
                raise ValueError("docx2txt not installed. Run: pip install docx2txt")
        else:
            raise ValueError(f"Unsupported file type: {file_extension}")
        
        # Filter out empty documents (some PDF pages might be blank)
        documents = [doc for doc in documents if doc.page_content.strip()]
        
        logger.info(f"Successfully loaded {len(documents)} non-empty document(s)")
        return documents
        
    except Exception as e:
        logger.error(f"Error loading document {file_path}: {e}")
        raise


def split_documents(documents: List[Document]) -> List[Document]:
    """
    Splits large documents into smaller chunks using LangChain's
    RecursiveCharacterTextSplitter.
    
    WHY DO WE NEED CHUNKING?
        Problem: A resume might be 5000 characters.
        OpenAI has token limits per request.
        We can't send the ENTIRE resume with every question.
        
        Solution: Split into chunks of ~1000 characters.
        When user asks something, we only send the RELEVANT chunks.
        This is the core idea of RAG!
    
    WHAT IS RecursiveCharacterTextSplitter?
        It's the SMART way to split text. It tries to split on:
        1. Paragraphs (\n\n) - best split points
        2. Lines (\n) - second choice
        3. Sentences (". ") - third choice
        4. Words (" ") - fourth choice
        5. Characters ("") - last resort
        
        This ensures chunks don't break in the MIDDLE of a sentence.
    
    CHUNK SIZE vs CHUNK OVERLAP:
        chunk_size=1000: Each chunk has ~1000 characters
        chunk_overlap=200: Last 200 chars of chunk N appear at
                          start of chunk N+1
        
        WHY OVERLAP? If an important sentence is at the boundary
        between two chunks, overlap ensures it appears in BOTH
        chunks, so retrieval won't miss it.
    
    Args:
        documents: List of Documents from load_document()
        
    Returns:
        List of smaller Document chunks
    """
    
    # Create the text splitter with our configured settings
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,         # ~1000 chars per chunk
        chunk_overlap=settings.chunk_overlap,   # 200 char overlap between chunks
        
        # Characters to try splitting on (in order of preference)
        separators=["\n\n", "\n", ". ", " ", ""],
        
        # Count by characters (alternative: count by tokens)
        length_function=len,
        
        # Keep the separator in the chunk for context
        is_separator_regex=False
    )
    
    # split_documents() returns new Document objects with same metadata
    # but smaller page_content
    chunks = text_splitter.split_documents(documents)
    
    logger.info(
        f"Split {len(documents)} document(s) into {len(chunks)} chunks "
        f"(chunk_size={settings.chunk_size}, overlap={settings.chunk_overlap})"
    )
    
    # Log a sample chunk for learning/debugging
    if chunks:
        logger.debug(f"Sample chunk 1: {chunks[0].page_content[:200]}...")
    
    return chunks


def process_document(file_path: str, user_id: int, resume_id: int) -> List[Document]:
    """
    Complete document processing pipeline:
    Load → Clean → Split → Add metadata
    
    This is the main function called by resume_service.py
    
    METADATA EXPLAINS:
        We add user_id and resume_id to each chunk's metadata.
        This lets us filter ChromaDB to only search chunks
        from a specific user's resume.
    
    Args:
        file_path: Path to uploaded file
        user_id: ID of the user who uploaded it
        resume_id: ID of the resume in our database
        
    Returns:
        List of Document chunks ready for embedding
    """
    logger.info(f"Processing document for user {user_id}, resume {resume_id}")
    
    # Step 1: Load the document
    documents = load_document(file_path)
    
    # Step 2: Add our custom metadata to each document
    # This is important for filtering later!
    for doc in documents:
        doc.metadata.update({
            "user_id": str(user_id),       # ChromaDB needs strings
            "resume_id": str(resume_id),
            "file_path": file_path,
        })
    
    # Step 3: Split into chunks
    chunks = split_documents(documents)
    
    # Step 4: Add metadata to each CHUNK too
    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = str(i)
        chunk.metadata["total_chunks"] = str(len(chunks))
    
    logger.info(f"Document processing complete: {len(chunks)} chunks ready for embedding")
    return chunks


def extract_text_preview(file_path: str, max_chars: int = 3000) -> str:
    """
    Extracts a text preview from a document.
    Used for storing in the Resume table (extracted_text column).
    
    Args:
        file_path: Path to the file
        max_chars: Maximum characters to extract
        
    Returns:
        Extracted text string
    """
    try:
        documents = load_document(file_path)
        
        # Combine all pages/sections
        full_text = "\n\n".join([doc.page_content for doc in documents])
        
        # Clean up extra whitespace
        full_text = " ".join(full_text.split())
        
        # Return preview (first max_chars characters)
        return full_text[:max_chars]
        
    except Exception as e:
        logger.error(f"Error extracting text preview: {e}")
        return ""
