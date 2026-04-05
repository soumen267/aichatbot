# AI Memory

## Project Overview
- Project name: `ai_chatbot`
- Purpose: Sticky.io API and documentation assistant built with a FastAPI backend and a lightweight web frontend.

## Tech Stack
- Backend: Python, FastAPI, Pydantic
- Frontend: HTML, CSS, JavaScript, Bootstrap 4
- AI/RAG: LangChain, Ollama
- Vector DB: Chroma
- Embedding model: `nomic-embed-text`
- LLM model: `llama3`
- Data format: JSON
- Testing: Python `unittest`

## Project Flow
- Frontend loads endpoint list from `/endpoints`
- User selects an endpoint or types a question
- Frontend sends query to `/chat`
- Backend checks:
  - small talk
  - endpoint lookup intent
  - documentation-only endpoint handling
  - schema/code response handling
- If structured logic matches, backend returns structured response data
- If structured logic does not match, backend falls back to RAG
- Frontend renders:
  - endpoint response
  - documentation response
  - code response
  - error/empty states

## Current Structure
- Backend entry: `main.py`
- Backend routes: `app/api/chat_routes.py`
- Endpoint logic: `app/services/endpoint_schema_service.py`
- RAG logic: `app/services/rag_service.py`
- Konnective doc loader: `app/services/konnective_doc_loader.py`
- App config: `app/core/config.py`
- Frontend markup: `frontend/index.html`
- Frontend styles: `frontend/styles.css`
- Frontend scripts: `frontend/script.js`
- Endpoint metadata: `app/data/endpoints.json`
- Konnective endpoint metadata: `app/data/konnective_endpoints.json`
- Konnective generated endpoint metadata: `app/data/konnective_endpoints.generated.json`
- Konnective endpoint backup: `app/data/konnective_endpoints.backup.json`
- Documentation content: `app/data/docs_content.json`
- Konnective documentation content: `app/data/konnective_docs_content.json`
- Docker image file: `Dockerfile`
- Docker compose file: `docker-compose.yml`
- Docker dependency file: `requirements-docker.txt`
- CI workflow: `.github/workflows/ci.yml`
- Environment example: `.env.example`
- Tests: `tests/test_endpoint_schema_service.py`

## Current Features
- Sticky endpoint sidebar with search
- Provider dropdown: Sticky, Konnective, Shopify
- API/code/documentation chat flow
- Documentation-only endpoint handling
- Code Definitions page content in chat
- Structured chat responses with:
  - `type`
  - `content`
  - `endpoint`
  - `source`
  - `language`
- Endpoint lookup responses like:
  - `what endpoint is used`
  - `endpoint of upsell`
- Frontend split into HTML/CSS/JS
- Bootstrap 4 based frontend structure
- Lazy-loaded RAG dependencies for better startup behavior
- Konnective provider-wise endpoint/data support
- Konnective importer scaffold for future doc-based endpoint generation
- Active Konnective endpoint file now comes from generated official collection import
- Dockerized backend run path
- Docker Compose support for local container run
- CI pipeline for tests and Docker image build
- Environment-based app config with safe defaults

## Important Notes
- Some code examples are generated from local schema data.
- Documentation-only items should not return fake API calls.
- `archive/` contains old archived project files and backups.
- `app/data/konnective_endpoints.json` is now based on generated data from the official Konnective Postman collection.
- `app/data/konnective_endpoints.backup.json` keeps the earlier manual Konnective endpoint file.
- Docker uses `requirements-docker.txt` instead of `requirements.txt` to avoid unsafe/noisy install entries.
- `.env` is not copied into the Docker image; `docker-compose.yml` loads it at runtime.

## Recent Changes
- Split frontend into separate files
- Added structured response format
- Added documentation rendering improvements
- Added endpoint alias improvements
- Added lazy-loading for Chroma/Ollama setup
- Added backend tests for key endpoint logic
- Cleaned unused frontend file and organized archive folder
- Added Konnective provider-wise endpoint/docs structure
- Added Konnective importer scaffold and generator script
- Switched active Konnective endpoint metadata to generated official collection-based data
- Added Dockerfile, `.dockerignore`, and `requirements-docker.txt`
- Added `docker-compose.yml` for local container run
- Added centralized app config and `.env.example`
- Added GitHub Actions CI for tests and Docker image build

## Update Rules
- When a feature is added, append it under `Current Features` and `Recent Changes`.
- When a file is added/removed/moved, update `Current Structure`.
- When important behavior changes, add a short note under `Important Notes`.
- Keep entries short and practical.

## Deployment Steps
- Create and activate Python environment
- Install dependencies from `requirements.txt`
- Ensure Ollama is installed and running if RAG/code generation fallback is needed
- Ensure required Ollama models are available:
  - `llama3`
  - `nomic-embed-text`
- Start backend server
- Open frontend from:
  - `/`
  - or `/frontend/`
- Verify:
  - endpoint list loads
  - `/endpoints` works
- `/chat` returns responses
- documentation pages render correctly

## Docker Run Flow
- Build and start with:
  - `docker compose up --build`
- App runs on:
  - `http://localhost:8000`
- Container uses:
  - `Dockerfile`
  - `requirements-docker.txt`
  - `.env`
- Persistent vector storage is mounted from:
  - `./storage` to `/app/storage`

## CI Flow
- Workflow file:
  - `.github/workflows/ci.yml`
- CI runs on:
  - push to `main`
  - push to `master`
  - every pull request
- Current CI steps:
  - install Python 3.11
  - install dependencies from `requirements-docker.txt`
  - run `python -m unittest tests.test_endpoint_schema_service`
  - build Docker image from `Dockerfile`

## How To Add Konnective Docs
- Add the official Konnective documentation URL under project notes or provider sources
- Add Konnective endpoint entries in `app/data/endpoints.json`
- For each Konnective entry include:
  - `provider: "konnective"`
  - `type`
  - `display_name`
  - `aliases`
  - `method`
  - `request_fields`
  - `sample_payload`
  - `source`
- If a Konnective page is documentation-only, add its content in `app/data/docs_content.json`
- If needed, add common search phrases/aliases for Konnective endpoint names
- Select `Konnective` in the frontend and test endpoint loading and chat responses

## How To Export From Collection
- Open the provider docs page
- Find the underlying public/Postman collection source
- Fetch the collection JSON
- Parse each request item
- Extract:
  - endpoint
  - method
  - request URL
  - request fields
  - example params or payload
  - source URL
- Save output into a generated provider-specific JSON file
- Review the generated file before replacing the active file
- Keep:
  - active file
  - generated file
  - backup file

## Konnective Collection Import Flow
- Source docs root: `https://apidocs.konnektive.com/`
- Importer service: `app/services/konnective_doc_loader.py`
- Importer script: `scripts/build_konnective_endpoint_map.py`
- Command:
  - `python scripts/build_konnective_endpoint_map.py`
- Generated output:
  - `app/data/konnective_endpoints.generated.json`
- Safe merge flow:
  - generate file
  - review generated output
  - backup current active file
  - replace active file only after review

## Change Log Template
- Date:
- Change:
- Files:
- Notes:
