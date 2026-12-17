"""Application settings, loaded from environment variables and .env."""

import os
from dotenv import load_dotenv

load_dotenv()

# --- API Keys ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# --- Model Settings ---
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# SentenceTransformers model, runs locally.
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# --- Vector Store Settings ---
COLLECTION_NAME = "tech_docs"

# Documents retrieved per query.
TOP_K_RESULTS = 3

# Maximum L2 distance to keep (0 = identical, 2 = unrelated).
SIMILARITY_THRESHOLD = 1.0

# --- Generation Settings ---
# Low temperature for factual, consistent answers.
TEMPERATURE = 0.2

# --- Conversation Settings ---
# Recent turns included in the prompt.
MAX_HISTORY_TURNS = 10

# --- API Usage Settings ---
# A question can use up to 3 API calls: rewrite, answer and grounding check.
def _env_bool(name, default):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}

# Only rewrite vague follow-up questions (saves 1 API call on clear first questions).
ENABLE_QUERY_REWRITING = _env_bool("ENABLE_QUERY_REWRITING", True)

# LLM-as-judge grounding check. Off by default: adds 1 API call per answer.
ENABLE_HALLUCINATION_CHECK = _env_bool("ENABLE_HALLUCINATION_CHECK", False)

# Retry Gemini calls when rate-limited instead of failing immediately.
GEMINI_MAX_RETRIES = int(os.getenv("GEMINI_MAX_RETRIES", "3"))

# Block queries with PII or secrets before they reach Gemini.
ENABLE_SENSITIVE_DATA_CHECKS = _env_bool("ENABLE_SENSITIVE_DATA_CHECKS", True)

# Optional topic guardrails (medical advice requests, etc.).
ENABLE_RESTRICTED_TOPIC_CHECKS = _env_bool("ENABLE_RESTRICTED_TOPIC_CHECKS", False)

# Log redacted compliance events (never logs raw sensitive text).
ENABLE_COMPLIANCE_LOGGING = _env_bool("ENABLE_COMPLIANCE_LOGGING", True)

# --- LangChain Pipeline ---
# RAG_MODE: "chain" (retrieve + LCEL) or "react" (LangGraph agent with tools)
RAG_MODE = os.getenv("RAG_MODE", "chain").strip().lower()
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
