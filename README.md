# Secure RAG Assistant

[![Tests](https://github.com/ddunmeyer/secure-rag-assistant/actions/workflows/tests.yml/badge.svg)](https://github.com/ddunmeyer/secure-rag-assistant/actions/workflows/tests.yml)
[![Deployment Checks](https://github.com/ddunmeyer/secure-rag-assistant/actions/workflows/deployment.yml/badge.svg)](https://github.com/ddunmeyer/secure-rag-assistant/actions/workflows/deployment.yml)

A retrieval-augmented generation (RAG) assistant with security controls at each stage of the pipeline. Questions are validated before they reach the model, sensitive data is tagged and redacted, weak retrieval results are filtered out, and answers can be checked against their sources.

Built with Python, LangChain, LangGraph, ChromaDB, SentenceTransformers, Google Gemini and Streamlit.

## Features

- **Input defense:** prompt-injection phrases, PII and credentials are blocked before any retrieval or LLM call.
- **Data classification:** documents, user input, retrieved chunks and model output are tagged by sensitivity, data type and source.
- **Redaction:** sensitive values are masked in audit logs and error messages.
- **Retrieval quality:** query rewriting for follow-up questions, similarity filtering, and a clear fallback when nothing relevant is found.
- **Answer monitoring:** sources and a confidence score with each answer, plus an optional LLM-as-judge hallucination check.
- **Two generation modes:** a LangChain LCEL chain (default) or a LangGraph ReAct agent that decides when to search.
- **Automated tests:** 16 unit and safety tests run in GitHub Actions on every push, with no live LLM calls.
- **Deployment:** a non-root Docker image, Kubernetes manifests, a Jenkins pipeline and Terraform for AWS.

## How it works

```mermaid
flowchart TD
    Q[User question] --> S[Validate input<br/>security.py]
    S -->|blocked| E[Safe error message]
    S -->|allowed| T[Tag and log, redacted<br/>compliance.py]
    T --> W[Rewrite follow-ups<br/>workflow.py]
    W --> R[(ChromaDB retrieval<br/>langchain_engine.py)]
    R --> F[Similarity filter<br/>filters.py]
    F -->|nothing relevant| B[Fallback response]
    F -->|relevant context| G[Gemini answer<br/>langchain_engine.py]
    G --> M[Confidence and optional<br/>grounding check<br/>monitoring.py]
    M --> A[Answer, sources, confidence<br/>app.py]
```

The diagram shows the default chain mode. See [ARCHITECTURE.md](ARCHITECTURE.md) for components, agent mode and design decisions.

## Getting started

Requires Python 3.11 or later and a [Gemini API key](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/ddunmeyer/secure-rag-assistant.git
cd secure-rag-assistant
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then add your GEMINI_API_KEY
streamlit run app.py
```

The app opens at `http://localhost:8501`. To use the command line instead:

```bash
python langchain_demo.py "What is Python?"
```

## Deployment

### Docker

With your key in `.env`:

```bash
docker compose up --build
```

The container runs as an unprivileged user with a read-only file system and no Linux capabilities. The embedding model is built into the image, and `.env` is never copied into it.

### Kubernetes

Works on Docker Desktop or any cluster that can pull the image. Set your registry and tag in `k8s/kustomization.yaml` if the image is not local.

```bash
docker build -t secure-rag-assistant:latest .
kubectl apply -f k8s/namespace.yaml
kubectl -n secure-rag-assistant create secret generic gemini-api-key --from-env-file=.env
kubectl apply -k k8s
kubectl -n secure-rag-assistant port-forward service/secure-rag-assistant 8501:80
```

The namespace enforces the Kubernetes `restricted` pod security standard.

### Jenkins

The `Jenkinsfile` builds the image, runs the tests inside it and scans it with Trivy. Critical vulnerabilities that have a fix stop the build. With the `DEPLOY` option on, the main branch is also published and rolled out to Kubernetes. Required plugins and credentials are listed at the top of the file.

### AWS with Terraform

`terraform/` defines an ECS Fargate service behind a load balancer, with an ECR repository. The Gemini key stays in Secrets Manager and is passed by reference, so it never appears in Terraform state.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars     # then edit the values
terraform init
terraform apply -target=aws_ecr_repository.app   # then push the image to repository_url
terraform apply
```

The app has no login, so access is limited to the IP ranges you list, and opening it to everyone is rejected. Set `certificate_arn` to serve HTTPS. These resources cost money while they run; `terraform destroy` removes them.

## Configuration

Set these in `.env`:

| Variable | Default | Purpose |
|----------|---------|---------|
| `GEMINI_API_KEY` | required | Gemini API key |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Generation model |
| `RAG_MODE` | `chain` | `chain` (LCEL) or `react` (LangGraph agent) |
| `ENABLE_SENSITIVE_DATA_CHECKS` | `true` | Block PII and secrets at input |
| `ENABLE_RESTRICTED_TOPIC_CHECKS` | `false` | Block configured topics, such as medical advice |
| `ENABLE_COMPLIANCE_LOGGING` | `true` | Write redacted audit events |
| `ENABLE_QUERY_REWRITING` | `true` | Rewrite vague follow-up questions |
| `ENABLE_HALLUCINATION_CHECK` | `false` | Check answers against sources (one extra API call) |
| `GEMINI_MAX_RETRIES` | `3` | Maximum attempts when rate limited |
| `CHROMA_PERSIST_DIR` | `./chroma_db` | Vector store location |

## Data protection

Each tagged item carries three labels:

| Label | Values |
|-------|--------|
| `sensitivity` | `public`, `internal`, `confidential`, `restricted` |
| `data_type` | `operational`, `pii`, `phi`, `financial`, `credential` |
| `source` | `user_input`, `document`, `retrieved`, `model_output` |

| Where data could leak | Control |
|-----------------------|---------|
| User input | Known PII and secret patterns are blocked before retrieval or generation |
| Audit logs | Text is redacted before it is written |
| Error messages | Exception text is redacted before display |
| Documents and retrieved chunks | Tagged at ingest and again at retrieval |

## Testing

```bash
python -m pytest
```

| File | Covers |
|------|--------|
| `tests/test_basic.py` | Redaction, tagging, input validation, filtering, conversation formatting |
| `tests/test_safety.py` | PII and injection blocking through the full pipeline, redacted errors |

A second workflow, `deployment.yml`, builds the image, runs the tests inside it, deploys it to a temporary Kubernetes cluster and checks that it responds. It also validates the Terraform configuration against a mocked AWS provider.

Live Gemini responses, the Streamlit interface, embedding quality and live AWS deployment are not covered by the automated checks.

## Project structure

| File | Purpose |
|------|---------|
| `app.py` | Streamlit interface |
| `rag_pipeline.py` | Pipeline orchestration |
| `langchain_engine.py` | Embeddings, vector store, LCEL chain and ReAct agent |
| `security.py` | Input validation and injection defense |
| `compliance.py` | Data classification, redaction and audit logging |
| `workflow.py` | Query rewriting and decomposition helpers |
| `filters.py` | Similarity filtering, fallbacks and error handling |
| `monitoring.py` | Confidence score and hallucination check |
| `conversation.py` | Conversation history |
| `data_loader.py` | Sample knowledge base |
| `config.py` | Settings |
| `langchain_demo.py` | Command-line interface |
| `Dockerfile`, `docker-compose.yml` | Container image and local run |
| `k8s/` | Kubernetes manifests |
| `Jenkinsfile` | Build, test, scan and deploy pipeline |
| `terraform/` | AWS infrastructure |

## Limitations

- Detection is pattern-based. It catches common formats and phrases and is not a full data-loss-prevention or prompt-injection solution.
- The knowledge base is static public sample text, with no real customer or employee data.
- Conversation history is kept in the Streamlit session only.
- The design borrows from SOC 2 principles. It is not a certification.
