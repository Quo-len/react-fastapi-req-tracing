# Requirements Traceability Tool

## 📌 Project Overview
The **Requirements Traceability Tool** is an automated environment designed to track the lifecycle of software requirements. It helps bridge the gap between initial user needs, architectural decisions, source code, and test cases by establishing semantic links between project artifacts.

This project implements various Natural Language Processing (NLP) and Information Retrieval (IR) techniques to automate the generation of Requirements Traceability Matrices (RTM) and dependency graphs.

## 🚀 Key Features
- **Requirement Upload & Segmentation:** Supports `.txt` files (and planned `.docx`), breaking them into atomic requirements.
- **Automated Tracing Algorithms:**
  - **Lexical:** Direct word matching with Dice coefficient.
  - **TF-IDF:** Frequency-based analysis using character n-grams.
  - **LSA (Latent Semantic Analysis):** Conceptual relationship mapping via SVD.
  - **BERT:** Contextual semantic understanding using multilingual transformer models.
- **Interactive Visualizations:**
  - **Matrix View:** Classic cross-table representation.
  - **Graph View:** Interactive node-edge graph using React Flow.
- **Project Management:** Create and save projects, track tracing metrics, and export results.
- **Analytics:** Comparative analysis of tracing methods and coverage statistics.

## 🛠 Tech Stack
- **Frontend:** React (TypeScript), Vite, Tailwind CSS, React Flow, Axios.
- **Backend:** FastAPI (Python), PostgreSQL (SQLAlchemy), Scikit-learn, Sentence-Transformers.
- **Infrastructure:** Docker (for PostgreSQL & pgAdmin).

## 📂 Project Structure
```text
├── client/          # React frontend application
├── server/          # FastAPI backend & tracing logic
├── testData/        # Sample requirements for testing (RU, UA, EN)
├── GEMINI.md        # Detailed project documentation (Ukrainian)
└── docker-compose.yaml # Infrastructure (PostgreSQL & pgAdmin)
```

## 🏁 Getting Started

### Prerequisites
- Node.js (v18+)
- Python (v3.10+)
- Docker (for PostgreSQL & pgAdmin)

### 1. Database Setup
Start the PostgreSQL container:
```bash
docker-compose up -d
```

### 2. Backend Setup
```bash
cd server
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt # See server/README.md for manual install if file is missing
uvicorn main:app --reload
```

### 3. Frontend Setup
```bash
cd client
npm install
npm run dev
```

## 📄 License
This project is developed for educational purposes (Coursework).
