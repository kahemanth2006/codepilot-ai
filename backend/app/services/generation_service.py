import os
import logging
from typing import List, Dict, Any, Optional

try:
    from langchain_groq import ChatGroq
    from langchain_core.messages import HumanMessage
except ImportError:
    ChatGroq = None
    HumanMessage = None

logger = logging.getLogger(__name__)

class GenerationException(Exception):
    """Custom exception for errors occurring during the generation phase."""
    pass

class GenerationService:
    """
    Service responsible for constructing prompts and communicating with the LLM 
    to generate answers based on retrieved context.
    """

    def __init__(self, llm_client: Optional[Any] = None):
        """
        Initializes the GenerationService.

        Args:
            llm_client (Optional[Any]): An optional pre-instantiated LLM client (e.g., ChatGroq).
                                        Allows dependency injection for testing or dynamic model swapping.
        """
        self.api_key = os.getenv("GROQ_API_KEY")
        # Defaulting to a strong, fast reasoning model if not specified
        self.model_name = os.getenv("GROQ_MODEL", "llama3-8b-8192")
        self._llm_client = llm_client

    @property
    def llm_client(self):
        """
        Lazily initializes the ChatGroq client. Ensures the model is loaded only once.
        """
        if self._llm_client is None:
            if ChatGroq is None:
                raise ImportError("langchain-groq is not installed. Please install it to use this service.")
            
            if not self.api_key:
                logger.error("GROQ_API_KEY environment variable is missing.")
                raise GenerationException("Configuration error: LLM API key is missing.")
            
            try:
                logger.info("Initializing ChatGroq client with model: %s", self.model_name)
                # Temperature is explicitly 0 to enforce deterministic, factual answers 
                # strictly tied to the provided context.
                self._llm_client = ChatGroq(
                    temperature=0.0,
                    model_name=self.model_name,
                    api_key=self.api_key
                )
            except Exception as e:
                # Log the specific error internally, but do not expose it
                logger.error("Failed to initialize ChatGroq client: %s", str(e))
                raise GenerationException("Failed to initialize LLM provider.")
                
        return self._llm_client

    def _sanitize_input(self, text: str) -> str:
        """
        Sanitizes user input to prevent prompt injection or excessively long queries.
        
        Args:
            text (str): Raw user input.
            
        Returns:
            str: Sanitized text.
        """
        if not text:
            return ""
        # Hard limit to prevent massive context overflow attacks
        return str(text).strip()[:4000]

    def build_prompt(self, question: str, contexts: List[Dict[str, Any]]) -> str:
        """
        Builds a structured prompt containing system instructions, retrieved code context, 
        and the user's question.

        Args:
            question (str): The user's sanitized query.
            contexts (List[Dict[str, Any]]): Retrieved code chunks from the vector store.

        Returns:
            str: The fully formatted prompt ready for the LLM.
        """
        system_instruction = (
            "You are an expert AI Software Engineering Assistant.\n"
            "Your task is to answer the developer's question based strictly on the provided codebase context.\n\n"
            "CRITICAL RULES:\n"
            "1. Answer ONLY using the provided context. Do not use outside knowledge.\n"
            "2. Never hallucinate functions, variables, or files that are not in the context.\n"
            "3. If the context does not contain sufficient information to answer the question, clearly state exactly: 'I do not have enough context to answer this question.'\n"
            "4. Explain code in a clear, developer-friendly manner.\n"
            "5. Explicitly mention the relevant file paths when providing code snippets or explanations.\n"
            "\n"
            "--- START OF REPOSITORY CONTEXT ---\n"
        )
        
        context_parts = []
        for i, ctx in enumerate(contexts, 1):
            file_path = ctx.get("file_path", "Unknown File")
            repo_path = ctx.get("repository_path", "Unknown Repo")
            content = ctx.get("content", "").strip()
            
            context_part = (
                f"[{i}] Repository: {repo_path} | File: {file_path}\n"
                "Code Chunk:\n"
                "```\n"
                f"{content}\n"
                "```\n"
            )
            context_parts.append(context_part)
            
        combined_context = "\n".join(context_parts)
        
        footer = (
            "--- END OF REPOSITORY CONTEXT ---\n\n"
            f"User Question: {question}\n\n"
            "Answer:"
        )
        
        return system_instruction + combined_context + footer

    def generate(self, question: str, contexts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Executes the generation phase by calling the LLM with the constructed prompt.

        Args:
            question (str): The user's query.
            contexts (List[Dict[str, Any]]): Retrieved code chunks.

        Returns:
            Dict[str, Any]: A structured dictionary containing the AI's answer, sources, and metadata.
        """
        clean_question = self._sanitize_input(question)
        
        # 1. Validate inputs
        if not clean_question:
            logger.warning("Empty question provided to generation service.")
            raise GenerationException("Question cannot be empty.")
            
        # 2. Return graceful response if no context is available
        if not contexts:
            logger.info("No context available. Returning graceful fallback response.")
            return {
                "answer": "I do not have enough context to answer this question.",
                "sources": [],
                "context_used": 0
            }

        logger.info("Generating answer using %d retrieved contexts.", len(contexts))
        
        try:
            # 3. Build the prompt
            prompt_text = self.build_prompt(clean_question, contexts)
            
            # Using standard LangChain message schema
            messages = [HumanMessage(content=prompt_text)]
            
            # 4. Call ChatGroq
            response = self.llm_client.invoke(messages)
            answer_text = response.content
            
            # Construct sources payload
            sources = []
            for ctx in contexts:
                sources.append({
                    "file_path": ctx.get("file_path"),
                    "chunk_id": ctx.get("id") if "id" in ctx else ctx.get("chunk_id"),
                    "repository": ctx.get("repository_path"),
                    "score": ctx.get("score")
                })
                
            logger.info("Successfully generated response.")
            
            # 5. Return structured format
            return {
                "answer": answer_text,
                "sources": sources,
                "context_used": len(contexts)
            }
            
        except Exception as e:
            # Log the full stack trace internally for debugging
            logger.error("LLM Generation failed due to an exception.", exc_info=True)
            # Raise a clean exception without exposing the stack trace to the caller/user
            raise GenerationException("Failed to generate response due to an internal LLM or network error.")
