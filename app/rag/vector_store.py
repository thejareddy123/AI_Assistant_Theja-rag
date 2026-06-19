# ==============================================================
# app/rag/vector_store.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   This is Step 2 of RAG: Embed chunks and store in ChromaDB.
#
#   WHAT IS A VECTOR DATABASE?
#   Regular DB stores: "Python is a programming language"
#   Vector DB stores: [0.23, -0.45, 0.87, 0.12, ...]  (numbers!)
#
#   These numbers are called EMBEDDINGS.
#   Similar meanings → similar numbers (mathematically close)
#   
#   So when you search "Python skills", it finds chunks about
#   "Python programming" even without exact word match!
#   This is SEMANTIC SEARCH.
#
# LANGCHAIN CONCEPTS USED:
#   - OpenAIEmbeddings: Converts text → vector numbers
#   - Chroma: LangChain wrapper for ChromaDB vector database
#
# DATA FLOW:
#   Text chunks → OpenAIEmbeddings → [0.23, -0.45...] → ChromaDB
# ==============================================================

from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain.schema import Document
from typing import List, Optional
from loguru import logger

from app.config.settings import settings


# --------------------------------------------------------------
# EMBEDDING MODEL (created once, reused)
# 
# OpenAIEmbeddings converts text to vectors using OpenAI's API.
# text-embedding-3-small: Cheaper, fast, great quality
# text-embedding-3-large: More expensive, highest quality
# 
# WHAT HAPPENS WHEN YOU EMBED?
#   Input:  "Python developer with 3 years experience"
#   Output: [0.023, -0.445, 0.871, 0.112, ...] (1536 numbers!)
# --------------------------------------------------------------
def get_embeddings() -> OpenAIEmbeddings:
    """
    Creates and returns the OpenAI embeddings model.
    Called lazily (only when needed) to avoid unnecessary API calls.
    """
    return OpenAIEmbeddings(
        api_key=settings.openai_api_key,
        model=settings.openai_embedding_model  # text-embedding-3-small
    )


def get_vector_store(collection_name: Optional[str] = None) -> Chroma:
    """
    Returns a LangChain Chroma vector store instance.
    
    WHAT IS A COLLECTION?
        Think of a collection like a table in a regular DB.
        We use ONE collection for all resumes (filtered by metadata).
        Alternative: one collection per user (more isolated but complex)
    
    Args:
        collection_name: Name of the ChromaDB collection.
                        Defaults to settings value.
    Returns:
        Chroma vector store ready for adding/searching documents
    """
    if collection_name is None:
        collection_name = settings.chroma_collection_name
    
    # Chroma() creates or connects to an existing ChromaDB collection
    # persist_directory: Where to save the data on disk
    # embedding_function: How to convert text to vectors
    return Chroma(
        collection_name=collection_name,
        embedding_function=get_embeddings(),
        persist_directory=settings.chroma_db_dir
    )


def add_documents_to_vector_store(
    chunks: List[Document],
    user_id: int,
    resume_id: int
) -> int:
    """
    Embeds document chunks and stores them in ChromaDB.
    
    STEP BY STEP:
    1. We receive text chunks (from document_processor.py)
    2. We create unique IDs for each chunk
    3. Chroma.add_documents() sends each chunk to OpenAI API
       which returns embedding vectors
    4. ChromaDB stores: chunk text + its vector + metadata
    
    Args:
        chunks: List of Document objects from document_processor.py
        user_id: User ID (stored in metadata for filtering)
        resume_id: Resume ID (stored in metadata for filtering)
        
    Returns:
        Number of chunks successfully stored
    """
    logger.info(f"Adding {len(chunks)} chunks to vector store for user {user_id}")
    
    vector_store = get_vector_store()
    
    # Create unique IDs for each chunk
    # Format: "user_{user_id}_resume_{resume_id}_chunk_{index}"
    # WHY? ChromaDB needs unique IDs to update/delete specific chunks
    ids = [
        f"user_{user_id}_resume_{resume_id}_chunk_{i}"
        for i in range(len(chunks))
    ]
    
    # add_documents():
    # 1. Calls OpenAI API to get embeddings for each chunk's text
    # 2. Stores (text + embedding + metadata) in ChromaDB
    # This may take a few seconds (API call per batch)
    vector_store.add_documents(
        documents=chunks,
        ids=ids
    )
    
    logger.info(f"✅ Successfully stored {len(chunks)} chunks in ChromaDB")
    return len(chunks)


def delete_resume_from_vector_store(user_id: int, resume_id: int) -> bool:
    """
    Deletes all chunks for a specific resume from ChromaDB.
    Called when user deletes a resume.
    
    Args:
        user_id: User ID
        resume_id: Resume ID to delete
        
    Returns:
        True if successful, False otherwise
    """
    try:
        vector_store = get_vector_store()
        
        # Delete by metadata filter
        # ChromaDB finds all chunks where metadata matches
        vector_store.delete(
            where={
                "$and": [
                    {"user_id": str(user_id)},
                    {"resume_id": str(resume_id)}
                ]
            }
        )
        
        logger.info(f"Deleted chunks for user {user_id}, resume {resume_id}")
        return True
        
    except Exception as e:
        logger.error(f"Error deleting from vector store: {e}")
        return False


def search_similar_chunks(
    query: str,
    user_id: int,
    resume_id: Optional[int] = None,
    k: int = None
) -> List[Document]:
    """
    Searches ChromaDB for chunks similar to the query.
    This is used in the retriever for RAG.
    
    SEMANTIC SEARCH EXPLANATION:
        Query: "What programming languages do I know?"
        
        ChromaDB:
        1. Converts query to vector: [0.21, -0.44, 0.89...]
        2. Finds chunks with CLOSEST vectors (similar meaning)
        3. Returns top-k most similar chunks
        
        Result: Chunks mentioning Python, JavaScript, SQL etc.
                even if they don't contain "programming languages"!
    
    Args:
        query: The user's question
        user_id: Filter to only this user's documents
        resume_id: Optional - filter to specific resume
        k: Number of results to return
        
    Returns:
        List of most relevant Document chunks
    """
    if k is None:
        k = settings.retriever_k
    
    vector_store = get_vector_store()
    
    # Build the metadata filter
    if resume_id:
        # Search only in this specific resume
        where_filter = {
            "$and": [
                {"user_id": str(user_id)},
                {"resume_id": str(resume_id)}
            ]
        }
    else:
        # Search across all of user's resumes
        where_filter = {"user_id": str(user_id)}
    
    # similarity_search_with_score returns (Document, score) tuples
    # Score is cosine distance: 0.0 = perfect match, 2.0 = opposite
    results = vector_store.similarity_search_with_score(
        query=query,
        k=k,
        filter=where_filter
    )
    
    # Log for debugging/learning
    for doc, score in results:
        logger.debug(f"Similarity: {score:.3f} | Chunk: {doc.page_content[:100]}...")
    
    # Return just the documents (without scores)
    return [doc for doc, score in results]
