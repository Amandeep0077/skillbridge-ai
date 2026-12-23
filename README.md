# SkillBridge AI — Career Skill Gap Analyzer & Personalized Learning Roadmap

An open-source, AI-powered full-stack web platform that bridges the gap between student skills and real-world industry role expectations without relying on paid LLM APIs.

## Core Modules

1. **User Authentication & Student Profile (`Module 1`)** — JWT + bcrypt auth, academic details, projects, internships, career domains, and self-assessed skills.
2. **Target Job Role Selection (`Module 2`)** — Searchable directory of 12+ technical roles (Backend Developer, Frontend Developer, Full Stack, Python/Java Developer, Data Analyst, Data Scientist, ML Engineer, AI Engineer, DevOps, Cloud, Cybersecurity) with AI-suggested adjacent skills.
3. **Industry Skill Requirement Engine (`Module 3`)** — Multi-source consensus requirements (`must_have`, `important`, `good_to_have`) plus a Job Description Consensus Analyzer that normalizes extracted skills and filters out one-off noise.
4. **AI-Powered Skill Gap Analysis (`Module 4`)** — Semantic skill matching via vector embeddings, clear separation between `Self-Reported`, `Quiz-Verified`, and unverified project mentions, overall & verified readiness scores, and practical verification quizzes.
5. **Personalized AI Learning Roadmap (`Module 5`)** — Dynamically generated 5-phase study plan tailored to each student's exact gaps, prerequisites, exercises, mini-projects, assessment criteria, and live progress/readiness updates.
6. **Free Learning Resource Recommendation Engine (`Module 6`)** — Filterable catalog of 100% free resources (MDN, freeCodeCamp, Official Python/FastAPI/PostgreSQL Docs, CS50, MIT OpenCourseWare, NPTEL, Hugging Face Learn, Microsoft Learn, Google Developers).

## Architecture

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Shadcn-styled UI, React Router, TanStack Query, Recharts.
- **Backend:** Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, JWT + bcrypt.
- **Database:** PostgreSQL + `pgvector` (`docker-compose.yml`), with seamless SQLite fallback for zero-config local development and testing.
- **AI/LLM Abstraction:** Swappable `BaseLLMProvider` (`OllamaLLMProvider` for Llama/Qwen + `RuleBasedFallbackProvider`) and `BaseEmbeddingProvider` (`SentenceTransformerProvider` / `OllamaEmbeddingProvider` / `LightweightSemanticProvider`).

## Quick Start (Local Development)

### 1. Backend
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
API docs: `http://127.0.0.1:8000/docs`

*(Optional)* To enable generative enrichment with local open-weight models via Ollama:
```powershell
ollama pull qwen2.5:3b
ollama serve
```

### 2. Frontend
```powershell
cd frontend
npm run dev
```
App URL: `http://localhost:5173`

**Demo Student Account:** `alex.student@skillbridge.ai` / `Student123!` (or click **"Try Demo Student Account"** on the login page).

## Docker Compose Deployment (PostgreSQL + pgvector + Ollama + Full Stack)
```bash
cp .env.example .env
docker compose up --build -d
```

## Running Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```
