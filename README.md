# Nexora AI

**Production Agentic Knowledge Intelligence Platform**

Nexora AI is a production-oriented AI platform designed to answer complex questions from organizational knowledge using advanced retrieval, agentic workflows, grounded generation, and measurable evaluation.

## Project Goal

The goal of Nexora AI is to go beyond basic vector-based RAG systems by combining:

- Multi-document ingestion
- Hybrid dense + sparse retrieval
- Metadata filtering
- Cross-encoder reranking
- Grounded response generation
- Source citations and claim-level validation
- Agent routing and tool calling
- Evaluation pipelines
- Production backend engineering
- Authentication and tenant isolation
- Structured logging and request tracking
- Containerization and deployment

## Key Features

- Secure user registration and JWT-based authentication
- PDF document upload and processing
- Project-based document organization
- Hybrid semantic and keyword search
- Context-aware question answering
- Cross-encoder reranking for retrieval relevance
- Source references in generated responses
- React-based web interface
- Persistent storage using PostgreSQL and Qdrant
- Containerized deployment using Docker Compose
- API health monitoring and structured logging

## API Reference

Base URL: `http://localhost:8000`

Interactive API documentation: `http://localhost:8000/docs`

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Register a new user |
| POST | `/auth/login` | Authenticate and obtain an access token |
| GET | `/auth/me` | Retrieve the authenticated user's profile |

### Documents

| Method | Endpoint | Description |
|---|---|---|
| POST | `/documents/upload` | Upload a PDF document |
| GET | `/documents` | List available documents |
| GET | `/documents/{document_id}` | Retrieve a document |
| DELETE | `/documents/{document_id}` | Delete a document |

### Projects

| Method | Endpoint | Description |
|---|---|---|
| POST | `/projects` | Create a project |
| GET | `/projects` | List projects |
| GET | `/projects/{project_id}` | Retrieve a project |
| DELETE | `/projects/{project_id}` | Delete a project |

### Retrieval and Question Answering

| Method | Endpoint | Description |
|---|---|---|
| POST | `/search` | Search indexed document content |
| POST | `/ask` | Generate document-grounded answers with citations |

### Monitoring

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check application health |
| GET | `/ready` | Check database, vector store, and LLM readiness |
| GET | `/metrics` | Retrieve application metrics |

Protected endpoints require authentication using a Bearer access token.

## Application Screenshots

### Login
![Nexora AI Login](docs/screenshots/login.png)

### Dashboard
![Nexora AI Dashboard](docs/screenshots/dashboard.png)

### Document Management
![Nexora AI Documents](docs/screenshots/documents.png)

### Question Answering
![Nexora AI Question Answering](docs/screenshots/question-answering.png)

## Current Status

The project has progressed beyond its initial foundation phase.

### Completed

- Python 3.12 development environment
- FastAPI backend architecture
- PostgreSQL database integration
- SQLAlchemy ORM and Alembic migrations
- JWT authentication and Argon2 password hashing
- User ownership and project-based data isolation
- PDF document ingestion and validation
- Qdrant vector database integration
- Dense and sparse hybrid retrieval
- Reciprocal Rank Fusion (RRF)
- Cross-encoder reranking
- Ollama LLM integration
- Grounded answer generation
- Source citations and claim-level citation validation
- Request ID middleware
- Structured JSON logging
- API health and readiness endpoints
- Automated tests with pytest
- Docker image and non-root container execution
- Docker Compose orchestration
- Persistent PostgreSQL and Qdrant volumes

## Architecture

```text
User
  |
  v
FastAPI
  |
  +------ Authentication / Authorization
  |
  +------ Project and Document Management
  |
  v
Agent Orchestrator
  |
  v
Hybrid Retrieval
  |
  +------ Dense Retrieval (Qdrant)
  |
  +------ Sparse Retrieval (BM25)
  |
  v
Reciprocal Rank Fusion
  |
  v
Cross-Encoder Reranking
  |
  v
Grounded LLM Response (Ollama)
  |
  v
Citation and Claim Validation
  |
  v
Response with Sources
```

## Technology Stack

| Category         | Technology             |
| ---------------- | ---------------------- |
| Language         | Python 3.12            |
| Backend          | FastAPI                |
| Validation       | Pydantic               |
| Database         | PostgreSQL 17          |
| ORM              | SQLAlchemy             |
| Migrations       | Alembic                |
| Vector Database  | Qdrant                 |
| Embeddings       | Sentence Transformers  |
| Retrieval        | Dense + BM25           |
| Rank Fusion      | Reciprocal Rank Fusion |
| Reranking        | Cross-Encoder          |
| LLM Runtime      | Ollama                 |
| LLM Model        | Qwen 2.5 1.5B          |
| PDF Processing   | pypdf                  |
| Authentication   | JWT + Argon2           |
| Testing          | pytest                 |
| Containerization | Docker                 |
| Orchestration    | Docker Compose         |

## Frontend

Nexora AI includes a React-based web interface for interacting with the platform.

**Technology:**
- React 19
- Vite
- JavaScript
- CSS

### Run the Frontend

Prerequisites: Node.js 22 or later.

```powershell
cd frontend
npm install
npm run dev
```

Open the development server in your browser:

```text
http://localhost:5173
```

The frontend communicates with the FastAPI backend through the configured `/api` proxy.

## Project Structure

```text
nexora-ai/
|-- frontend/
|   |-- src/
|   |   |-- App.jsx
|   |   |-- Auth.jsx
|   |   |-- api.js
|   |   `-- ...
|   |-- package.json
|   `-- vite.config.js
|-- app/
|   |-- api/
|   |-- core/
|   |-- models/
|   |-- repositories/
|   |-- schemas/
|   |-- services/
|   |-- utils/
|   `-- main.py
|-- docs/
|-- migrations/
|-- scripts/
|-- tests/
|-- uploads/
|-- Dockerfile
|-- compose.yaml
|-- .dockerignore
|-- .env.example
|-- requirements.txt
|-- alembic.ini
`-- README.md
```

## Running with Docker Compose

### Prerequisites

- Docker Desktop
- Docker Compose
- Ollama installed and running on the Windows host
- Required Ollama model available locally

### Environment Configuration

Create the following local environment files in the project root. These files are intentionally excluded from Git.

**1. `.env.compose`**

Contains the API configuration:

```dotenv
DATABASE_URL=postgresql+psycopg://nexora:YOUR_PASSWORD@postgres:5432/nexora
JWT_SECRET_KEY=YOUR_SECURE_RANDOM_SECRET
QDRANT_URL=http://qdrant:6333
OLLAMA_URL=http://host.docker.internal:11434
```

Use the actual PostgreSQL password configured for your database. Generate a strong JWT secret of at least 43 characters.

**2. `.env.postgres`**

Contains PostgreSQL initialization settings:

```dotenv
POSTGRES_USER=nexora
POSTGRES_PASSWORD=YOUR_PASSWORD
POSTGRES_DB=nexora
```

The PostgreSQL password must match the password in `.env.compose`.

Do not commit these files or expose their secret values.

### Persistent Volumes

The Compose configuration uses two external Docker volumes and one Compose-managed uploads volume, plus a local Hugging Face model cache (.docker-cache/huggingface).

- nexora_postgres_data - PostgreSQL database storage
- nexora_qdrant_storage - Qdrant vector storage

The PostgreSQL and Qdrant external volumes must exist before starting the Compose services. Existing deployments should reuse their existing volumes to preserve data.

### Start Ollama

Ensure Ollama is running on the Windows host and the configured model is available:

```powershell
ollama list
```

The default configuration uses:

```text
qwen2.5:1.5b
```

### Start Nexora AI

Open PowerShell in the project directory:

```powershell
docker compose up -d
```

To rebuild the API image after code or dependency changes:

```powershell
docker compose up -d --build
```

### Check Container Status

```powershell
docker compose ps
```

### Check Application Readiness

```powershell
Invoke-RestMethod http://localhost:8000/ready
```

A successful response should report:

- `status`: `ready`
- `database`: `True`
- `qdrant`: `True`
- `ollama`: `True`

### View Logs

```powershell
docker compose logs --tail 50
```

To inspect only API logs:

```powershell
docker compose logs --tail 50 api
```

### Stop Services

```powershell
docker compose down
```

**Important:** Do not use `docker compose down -v` for routine shutdown. Preserve the PostgreSQL and Qdrant persistent volumes.

## Testing

Run the automated test suite from the Python virtual environment:

```powershell
pytest -v
```

## Development Principles

This project is being built with the following principles:

- No fabricated benchmark results
- No unnecessary architectural complexity
- Measurable retrieval and generation quality
- Production-style backend design
- Security-aware AI engineeringgit diff --check

- Automated testing from early development
- Clean Git history
- Clear documentation of design decisions
- Persistent and recoverable application data

## Author

Pratik Tekade
