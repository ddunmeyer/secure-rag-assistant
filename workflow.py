"""Query transformation for better retrieval.

- rewrite_query: resolves vague follow-ups into specific search queries.
- decompose_query / multi_hop_retrieve: split multi-part questions and retrieve
  for each part. Standalone helpers; run_rag() does not call them.
"""

from langchain_engine import invoke_llm_text, retrieve_with_scores


def rewrite_query(original_query, conversation_context=""):
    """
    Use Gemini to rewrite the user's query for better semantic search.

    Args:
        original_query:      The user's original question.
        conversation_context: Recent conversation history (helps resolve
                              pronouns like "it" or "that").

    Returns:
        A rewritten query string, or the original if rewriting fails.
    """
    try:
        context_section = ""
        if conversation_context:
            context_section = f"\nPrevious conversation:\n{conversation_context}\n"

        prompt = f"""Rewrite the following user question into a clearer, more specific question suitable for semantic search over a technical knowledge base about Python, machine learning, databases, APIs, and AI concepts.
{context_section}
Original question: {original_query}

Instructions:
- Resolve vague pronouns like "it", "that", or "they" using conversation context when available
- Make the question specific and use technical vocabulary where appropriate
- Return ONLY the rewritten question, nothing else
- Keep it under 500 characters"""

        rewritten = invoke_llm_text(prompt, temperature=0.1)
        if rewritten and len(rewritten) < 500:
            return rewritten
        return original_query
    except Exception:
        return original_query


def decompose_query(query):
    """
    Break a complex multi-part question into simpler sub-questions.

    Args:
        query: A question that may contain multiple distinct topics.

    Returns:
        A list of sub-question strings (up to 3), or [query] if it's
        already simple or if decomposition fails.
    """
    try:
        prompt = f"""Analyze this question. If it covers multiple distinct topics, split it into 2-3 simpler sub-questions (one per line). If it is already a single simple question, return it unchanged on one line.

Question: {query}

Return only the sub-questions, one per line, with no numbering or bullets."""

        raw = invoke_llm_text(prompt, temperature=0.1)
        lines = [line.strip() for line in raw.strip().split("\n")]
        sub_questions = []
        for line in lines:
            cleaned = line.lstrip("0123456789.-) ")
            if len(cleaned) > 10:
                sub_questions.append(cleaned)
        if not sub_questions:
            return [query]
        return sub_questions[:3]
    except Exception:
        return [query]


def multi_hop_retrieve(query, n_per_hop=2):
    """
    Retrieve documents for each sub-question and combine the results.

    Steps:
      1. Decompose the query into sub-questions
      2. Embed and search for each sub-question independently
      3. Combine results, removing duplicates

    Args:
        query:     The original complex query.
        n_per_hop: Documents to retrieve per sub-question.

    Returns:
        A deduplicated list of relevant document strings.
    """
    sub_queries = decompose_query(query)

    all_documents = []
    seen_documents = set()

    for sub_query in sub_queries:
        docs, _, _ = retrieve_with_scores(sub_query, k=n_per_hop)

        for doc in docs:
            if doc not in seen_documents:
                seen_documents.add(doc)
                all_documents.append(doc)

    return all_documents
