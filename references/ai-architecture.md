# AI & LLM Architecture Analysis

Activate only on real usage evidence (imports + call sites), not just a dependency listing.

## Detect
LLM SDKs/HTTP calls (OpenAI-compatible, Anthropic, Bedrock, Vertex, Azure, local: vLLM, TGI, Ollama, llama.cpp, Triton, TorchServe, Ray Serve, KServe); gateways/routers (LiteLLM, Portkey, custom); frameworks (LangChain, LlamaIndex, Haystack, Semantic Kernel, DSPy, AutoGen, CrewAI, LangGraph); embeddings; vector stores (pgvector, Qdrant, Weaviate, Milvus, Chroma, FAISS, Pinecone, OpenSearch, Redis); rerankers; MCP servers/clients; guardrails.

## Analyze
- **Providers/models**: names and config source (env/config key, never key values), base URLs, fallbacks, routing rules.
- **Prompts**: where stored (code, files, DB, prompt registry), templating, versioning, system vs user composition, injection-defense measures.
- **RAG**: ingestion (loaders, chunking size/overlap, metadata), embedding model and dimension, index type, retrieval (top-k, hybrid, filters, MMR), reranking, context assembly/truncation, citation handling, refresh/reindex strategy.
- **Agents/tools**: loop structure, tool registry (names, schemas, side effects), planner/executor, memory, termination/step limits, human-in-the-loop, sandboxing of code/tool execution.
- **Serving**: engine, model weights source, quantization, batching, parallelism, GPU requirements (declared only), context length, max tokens, concurrency, autoscaling, model caching/warm-up.
- **Request handling**: streaming (SSE/WebSocket), token accounting, rate limiting, retries/timeouts, caching (semantic/exact), cost tracking, logging of prompts (privacy!).
- **Safety**: input/output filters, PII handling, authz on retrieved data (tenant isolation), key management.

## Diagrams
AI system architecture; LLM serving architecture; RAG pipeline (ingest + query); agent workflow (state/loop); AI request lifecycle (sequence: client → API → auth → retrieval → prompt build → model → post-process → response); external provider integration.

## Document request journey
Walk one real request end-to-end with file:line at each hop. Mark hops you couldn't trace as Unknown.

## Assessment checks
Unbounded context/token use; no timeout/retry/backoff; missing fallback; prompt/PII in logs; tool execution without sandbox/allowlist; no tenant filter in retrieval; embedding model mismatch between ingest and query; sync blocking inference in request path; no streaming for long outputs; no eval/regression tests for prompts.
