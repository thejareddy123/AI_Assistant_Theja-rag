# ==============================================================
# app/rag/retriever.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   This is Step 3 of RAG: Retrieve relevant context.
#
#   A "retriever" is LangChain's abstraction for "given a query,
#   find relevant documents." It wraps the vector store search.
#
# LANGCHAIN CONCEPTS USED:
#   - VectorStoreRetriever: Retrieves docs based on similarity
#   - invoke(): The standard way to call a retriever
#
# SIMPLE ANALOGY:
#   You're a librarian. Someone asks "books about machine learning."
#   You don't read every book. You check the index cards.
#   The retriever is like those index cards - fast lookup by topic.
# ==============================================================

from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain.schema import Document
from langchain.retrievers import ContextualCompressionRetriever
from langchain.retrievers.document_compressors import LLMChainExtractor
from typing import List, Optional
from loguru import logger

from app.config.settings import settings
from app.rag.vector_store import get_vector_store, get_embeddings


def get_retriever(
    user_id: int,
    resume_id: Optional[int] = None,
    k: Optional[int] = None
):
    """
    Creates a LangChain retriever for a specific user's documents.
    
    HOW RETRIEVER WORKS:
        retriever = get_retriever(user_id=1)
        docs = retriever.invoke("What Python skills do I have?")
        # Returns 4 most relevant chunks from user 1's resume
    
    WHY A RETRIEVER INSTEAD OF DIRECT SEARCH?
        LangChain retrievers have a standard interface (.invoke())
        This means we can swap them: vector search → BM25 → hybrid
        without changing the code that USES the retriever.
    
    Args:
        user_id: Only retrieve this user's documents
        resume_id: Optional - only retrieve from specific resume
        k: Number of documents to retrieve (default: settings.retriever_k)
    
    Returns:
        A LangChain retriever object
    """
    if k is None:
        k = settings.retriever_k
    
    vector_store = get_vector_store()
    
    # Build search kwargs (passed to similarity_search internally)
    search_kwargs = {"k": k}
    
    # Add metadata filter for user isolation
    # IMPORTANT: Users should NEVER see each other's resumes!
    if resume_id:
        search_kwargs["filter"] = {
            "$and": [
                {"user_id": str(user_id)},
                {"resume_id": str(resume_id)}
            ]
        }
    else:
        search_kwargs["filter"] = {"user_id": str(user_id)}
    
    # as_retriever() converts the Chroma vector store to a retriever
    # search_type="similarity": Returns most similar chunks
    # Other options: "mmr" (diversity), "similarity_score_threshold"
    retriever = vector_store.as_retriever(
        search_type="similarity",
        search_kwargs=search_kwargs
    )
    
    logger.debug(f"Created retriever for user {user_id}, resume {resume_id}, k={k}")
    return retriever


def retrieve_context(
    query: str,
    user_id: int,
    resume_id: Optional[int] = None,
    k: Optional[int] = None
) -> tuple[List[Document], str]:
    """
    Retrieves relevant document chunks for a query.
    Returns both the documents and a formatted context string.
    
    This is the main function called by the chat service.
    
    Args:
        query: The user's question
        user_id: User to retrieve for
        resume_id: Optional specific resume
        k: Number of chunks to retrieve
        
    Returns:
        Tuple of (List[Document], formatted_context_string)
    """
    logger.info(f"Retrieving context for query: '{query[:50]}...' user={user_id}")
    
    retriever = get_retriever(user_id=user_id, resume_id=resume_id, k=k)
    
    # invoke() is the standard LangChain way to run a retriever
    # It takes a query string and returns List[Document]
    relevant_docs = retriever.invoke(query)
    
    if not relevant_docs:
        logger.warning(f"No relevant documents found for user {user_id}")
        return [], ""
    
    logger.info(f"Retrieved {len(relevant_docs)} relevant chunks")
    
    # Format the context as a readable string for the prompt
    context_string = format_context(relevant_docs)
    
    return relevant_docs, context_string


def format_context(documents: List[Document]) -> str:
    """
    Formats retrieved Document chunks into a readable context string
    that we'll inject into the prompt.
    
    EXAMPLE OUTPUT:
        --- Section 1 ---
        John Doe
        Software Engineer | Mumbai, India
        john.doe@email.com | +91-9876543210
        
        --- Section 2 ---
        EXPERIENCE
        Senior Python Developer at TechCorp (2021-Present)
        - Built microservices using FastAPI and Docker
        ...
    
    Args:
        documents: List of retrieved Document chunks
        
    Returns:
        Formatted string to insert into the prompt
    """
    if not documents:
        return "No resume content available."
    
    sections = []
    for i, doc in enumerate(documents, 1):
        section = f"--- Resume Section {i} ---\n{doc.page_content.strip()}"
        sections.append(section)
    
    return "\n\n".join(sections)
