# Requirements Traceability - Server

## ⚙️ Overview

The backend is a high-performance API built with FastAPI that handles data persistence, user authentication, and the core tracing logic using various NLP algorithms.

## 🛠 Tech Stack

- **Framework:** [FastAPI](https://fastapi.tiangolo.com/)
- **Database:** [MongoDB](https://www.mongodb.com/) with [Motor](https://motor.readthedocs.io/) (Async Driver)
- **NLP & ML:**
  - [Scikit-learn](https://scikit-learn.org/) (TF-IDF, LSA, Cosine Similarity)
  - [Sentence-Transformers](https://www.sbert.net/) (BERT/Transformer models)
  - [NumPy](https://numpy.org/)
- **Authentication:** JWT (JSON Web Tokens) with `passlib` and `python-jose`

## 🧠 Tracing Algorithms

The server implements several methods to identify links between requirements:

1. **Lexical:** Uses Dice coefficient and basic linguistic preprocessing (stemming, stop-word removal).
2. **TF-IDF:** Statistical measure to evaluate word importance in a document collection.
3. **LSA (Latent Semantic Analysis):** Reduces dimensionality to find latent concepts.
4. **BERT (Bidirectional Encoder Representations from Transformers):** Deep learning approach for high-quality semantic similarity.

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- MongoDB instance (running via Docker or locally)

### Installation

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate # On Windows: venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install fastapi uvicorn motor python-dotenv scikit-learn sentence-transformers pydantic[email] passlib[bcrypt] python-jose[cryptography] huggingface_hub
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

Create a `.env` file in the `server` directory:

```env
MONGODB_URL=mongodb://localhost:27017
SECRET_KEY=your_super_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
HF_TOKEN=your_huggingface_token (optional, for BERT models)
```
