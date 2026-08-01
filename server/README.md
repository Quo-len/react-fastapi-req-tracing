# Requirements Traceability - Server

## ⚙️ Overview

The backend is a high-performance API built with FastAPI that handles data persistence, user authentication, and the core tracing logic using various NLP algorithms.

## 🛠 Tech Stack

- **Framework:** [FastAPI](https://fastapi.tiangolo.com/)
- **Database:** [PostgreSQL](https://www.postgresql.org/) with [SQLAlchemy](https://www.sqlalchemy.org/) and [asyncpg](https://magicstack.github.io/asyncpg/)
- **NLP & ML:**
  - [Scikit-learn](https://scikit-learn.org/) (TF-IDF, LSA, Cosine Similarity)
  - [Sentence-Transformers](https://www.sbert.net/) (BERT/Transformer models)
  - [NumPy](https://numpy.org/)
- **Authentication:** JWT (JSON Web Tokens) with `passlib` and `python-jose`

## 🏗 Project Architecture

The server follows a modular architecture for better maintainability:

- `routers/`: API endpoints and request handling.
- `crud/`: Modular database operations (Projects, Requirements, Links, Experiments).
- `logic/`: Core tracing algorithms and NLP processing.
- `models/`: SQLAlchemy database models.
- `schemas/`: Pydantic validation schemas.
- `auth.py`: Authentication and security logic.
- `database.py`: Database connection and session management.

## 🧠 Tracing Algorithms

The server implements several methods to identify links between requirements:

1. **Lexical:** Uses Dice coefficient and basic linguistic preprocessing (stemming, stop-word removal).
2. **TF-IDF:** Statistical measure to evaluate word importance in a document collection using character N-grams.
3. **LSA (Latent Semantic Analysis):** Reduces dimensionality via SVD to find latent semantic concepts.
4. **BERT (Bidirectional Encoder Representations from Transformers):** Deep learning approach using multilingual transformer models for high-quality semantic similarity.

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- PostgreSQL instance (running via Docker or locally)

### Installation

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate # On Windows: venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Server

```bash
uvicorn main:app --reload
```

## 📖 API Documentation

Once the server is running, you can access the interactive API docs:

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

## ⚙️ Environment Variables

Create a `.env` file in the `server` directory (or copy `.env.example`):

```bash
cp .env.example .env
```

```env
# Database connection string (PostgreSQL with asyncpg)
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/traceability_db

# Security & JWT Authentication
SECRET_KEY=your_super_secret_key_change_in_production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Hugging Face Access Token (optional, for gated models or higher rate limits)
HF_TOKEN=your_huggingface_token_here
```

| Variable | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `DATABASE_URL` | Yes | `postgresql+asyncpg://postgres:password@localhost:5432/traceability_db` | Async PostgreSQL database connection URL |
| `SECRET_KEY` | Yes | `your-secret-key-change-in-production` | Secret key for signing JWT tokens |
| `ALGORITHM` | No | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `30` | JWT token lifetime in minutes |
| `HF_TOKEN` | No | _None_ | Hugging Face token for downloading transformer models |
