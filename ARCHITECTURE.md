# Architecture

The app has two flows: indexing at startup, and a query pipeline that runs for each question. `rag_pipeline.py` orchestrates both around the LangChain components in `langchain_engine.py`.

## Indexing

```mermaid
flowchart LR
    D[data_loader.py] --> T[Tag metadata<br/>compliance.py]
    T --> E[Embed<br/>all-MiniLM-L6-v2]
    E --> C[(ChromaDB)]
```

Documents are embedded locally and persisted. The index is rebuilt when the number of documents or the metadata version changes.

## Query pipeline

| Step | Module | What happens |
|------|--------|--------------|
| 1. Validate | `security.py` | Rejects empty, oversized, injection, PII and secret input |
| 2. Tag | `compliance.py` | Labels the input and writes a redacted audit event |
| 3. Rewrite | `workflow.py` | Resolves vague or follow-up questions (optional) |
| 4. Retrieve | `langchain_engine.py` | Finds the closest chunks in ChromaDB |
| 5. Filter | `filters.py` | Drops weak matches, or returns a fallback |
| 6. Generate | `langchain_engine.py` | Calls Gemini with the retrieved context |
| 7. Monitor | `monitoring.py` | Scores confidence and optionally checks grounding |

Steps 1 and 2 finish before anything is sent to an external service.

## Generation modes

| `RAG_MODE` | Behavior |
|------------|----------|
| `chain` (default) | Retrieve, filter, then answer with a LangChain LCEL chain |
| `react` | A LangGraph ReAct agent calls a `search_knowledge_base` tool when it needs context |

In `react` mode the agent runs its own searches. The sources, confidence score and grounding check come from a separate retrieval for the same question, and the fallback step does not apply.

## External services

- **Google Gemini API:** query rewriting, answers and the optional grounding check.
- **ChromaDB and SentenceTransformers:** run locally. The embedding model is downloaded on first use.

## Design decisions

- **Validate at the boundary.** Unsafe input is rejected before retrieval or any LLM call.
- **One responsibility per module.** Security, filtering and monitoring can be tested without the LLM.
- **Degrade gracefully.** Weak retrieval, rate limits and API errors return clear, redacted messages.
- **Control cost.** Query rewriting and the grounding check can be switched off to reduce API calls.
