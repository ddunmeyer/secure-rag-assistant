"""Similarity filtering, fallbacks and safe error messages.

ChromaDB always returns the nearest documents, even when nothing is relevant.
Results beyond the similarity threshold are dropped, and the pipeline returns
a clear fallback instead of generating an answer from unrelated context.
"""

from config import SIMILARITY_THRESHOLD
from compliance import redact_for_display


def filter_by_threshold(documents, distances, threshold=SIMILARITY_THRESHOLD):
    """
    Keep only documents that are similar enough to the query.

    Args:
        documents:  List of document strings from ChromaDB.
        distances:  List of L2 distance values (one per document).
        threshold:  Max allowed distance. Documents with distance above
                    this are considered too dissimilar to be useful.

    Returns:
        (filtered_documents, filtered_distances) — only the passing pairs.
    """
    filtered_docs = []
    filtered_distances = []
    for doc, distance in zip(documents, distances):
        if distance <= threshold:
            filtered_docs.append(doc)
            filtered_distances.append(distance)
    return filtered_docs, filtered_distances


def has_relevant_results(documents):
    """Return True if at least one document passed the threshold filter."""
    return len(documents) > 0


def get_fallback_response():
    """
    Return a helpful message when no relevant documents were found.

    Returns:
        A string explaining why no answer was generated and what to try instead.
    """
    return (
        "I couldn't find relevant information in the knowledge base to answer that question. "
        "Please try rephrasing your question or ask about supported topics such as "
        "Python, machine learning, databases, APIs, or AI concepts."
    )


def handle_api_error(error):
    """
    Convert a raw API exception into a user-friendly message.

    Args:
        error: An Exception caught from a Gemini API call.

    Returns:
        A plain-English string describing what went wrong.
    """
    error_str = str(error).lower()

    if "rate limit" in error_str or "quota" in error_str or "resource_exhausted" in error_str:
        return (
            "The AI service is temporarily unavailable due to rate limits. "
            "Please wait 30–60 seconds and try again. "
            "On the free tier, avoid rapid follow-up questions. "
            "You can also set ENABLE_HALLUCINATION_CHECK=false in your .env file "
            "to reduce API usage."
        )
    elif "api key" in error_str or "authentication" in error_str or "invalid_api_key" in error_str:
        return (
            "There's a problem with the API key. "
            "Please check that your GEMINI_API_KEY in the .env file is correct."
        )
    else:
        return (
            "An unexpected error occurred while generating a response. "
            f"Please try again. (Error: {redact_for_display(str(error))[:100]})"
        )
