"""Answer quality monitoring.

- Grounding check: an LLM-as-judge call compares the answer with the retrieved
  sources. Enabled with ENABLE_HALLUCINATION_CHECK (adds one API call per answer).
- Confidence: derived from retrieval distances, with no extra API call.
"""

from langchain_engine import invoke_llm_text


def check_hallucination(answer, context_docs):
    """
    Ask Gemini to evaluate whether the generated answer is grounded in
    the source documents that were retrieved.

    Args:
        answer:       The answer our app generated.
        context_docs: The documents we retrieved and used as context.

    Returns:
        A dictionary with:
          - "verdict":     "GROUNDED", "PARTIAL", or "HALLUCINATED"
          - "is_grounded": True if verdict is GROUNDED, False otherwise
          - "warning":     A warning string to show the user (empty if grounded)
    """
    try:
        context = "\n\n".join(
            [f"Document {i+1}: {doc}" for i, doc in enumerate(context_docs)]
        )

        prompt = f"""You are evaluating whether an AI answer is supported by source documents.

Source Documents:
{context}

Answer to evaluate:
{answer}

Classify the answer using exactly ONE of these verdicts:
- GROUNDED: The answer is fully supported by the source documents.
- PARTIAL: The answer is mostly supported but includes some information beyond the sources.
- HALLUCINATED: The answer contains significant information not found in the sources.

Respond with exactly one word: GROUNDED, PARTIAL, or HALLUCINATED."""

        verdict = invoke_llm_text(prompt, temperature=0.0).strip().upper()

        if verdict not in ("GROUNDED", "PARTIAL", "HALLUCINATED"):
            verdict = "PARTIAL"

        if verdict == "GROUNDED":
            warning = ""
        elif verdict == "PARTIAL":
            warning = "Note: This answer may include some information beyond the provided sources."
        else:
            warning = "Warning: This answer may contain information not found in the source documents."

        return {
            "verdict": verdict,
            "is_grounded": verdict == "GROUNDED",
            "warning": warning,
        }
    except Exception:
        return {"verdict": "UNKNOWN", "is_grounded": True, "warning": ""}


def calculate_confidence(distances):
    """
    Convert ChromaDB similarity distances into a 0–1 confidence score.

    Args:
        distances: A list of L2 distance values from ChromaDB.
                   0.0 = identical vectors, 2.0 = completely different.

    Returns:
        A float between 0.0 (not confident) and 1.0 (very confident).
    """
    if not distances:
        return 0.0
    avg_distance = sum(distances) / len(distances)
    confidence = max(0.0, 1.0 - (avg_distance / 2.0))
    return round(confidence, 2)
