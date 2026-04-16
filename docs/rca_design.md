# RCA Agent Design Document

## Overview
The RCA (Root Cause Analysis) Agent is an extension to the PM Agent, providing AI-driven analysis for benchmark discrepancies. It integrates LLMs/SLMs for intelligent insights, using orchestration and knowledge retrieval.

## Architecture
### Components
- **`rca_decision_engine.py`**: Main evaluator with LangGraph workflow.
- **`tools/llm_analyzer.py`**: Handles inference via DeepInfra and Groq with model validation.
- **`tools/knowledge_retriever.py`**: Qdrant-based retrieval with fallback to local docs.
- **`tools/excel_reader.py`**: Reads workfiles for comparison.
- **`email_utils.py`**: Separate email preparation for RCA reports.

### Workflow (LangGraph)
1. **Retrieve**: Fetch knowledge from Qdrant or docs.
2. **Analyze**: Call LLM with prompt including tools data, workfile, and knowledge.
3. **Validate**: Basic analysis of insights vs. data.

### Data Flow
- **Input**: benchmark_id, date, optional PM context.
- **Processing**: Load config, validate model, orchestrate analysis.
- **Output**: Insights (string), validation (string), knowledge used (list), status.

### Configuration
- **Global (`benchmarks/config/global.yaml`)**: `llm.deepinfra_models`, `llm.groq_models`, `llm.default_model`, `llm.default_primary_model`, `llm.default_secondary_model`.
- **Per-Benchmark (`{benchmark_id}.yaml`)**: `rca.llm_integration` (`primary_model`, `secondary_model`, `temperature`, etc.), `rca.output` (email settings), `rca.knowledge` (Qdrant collection).
- **Environment (`.env`)**: API keys and URLs.

### Knowledge Sources
- **Qdrant**: Vector DB for historical data (optional).
- **Docs Fallback**: `docs/*.md` (general) + `benchmarks/config/{benchmark_id}.md/.adoc/.txt` (specific).

### Model Validation
- Validates `primary_model` against `llm.deepinfra_models`.
- Validates `secondary_model` against `llm.groq_models`.
- If both are missing, falls back to backward-compatible `model` and resolves defaults from global config.

### Inference Flow
- Load env vars for keys/URLs.
- Resolve models from benchmark config (`primary_model`/`secondary_model`) or global defaults.
- Try DeepInfra first with `primary_model`; on failure, try Groq with `secondary_model`.
- Return content or fallback.

### Email Reporting
- Separate `prepare_rca_email_message` for styled HTML.
- Includes insights, validation, knowledge.
- Uses TO/CC/BCC from config.

## Dependencies
- **LangGraph**: Orchestration.
- **Qdrant-Client**: Knowledge retrieval.
- **DeepInfra/Groq APIs**: Inference.
- **Python-Dotenv**: Env loading.

## Testing
- **Endpoint**: `/benchmarks/{id}/rca?date=...`.
- **Mock Data**: Use sample workfiles/docs.
- **Validation**: Check logs for provider attempts and fallbacks.

## Future Enhancements
- Advanced embeddings for Qdrant.
- Multi-agent orchestration.
- Integration with PM Agent triggers.