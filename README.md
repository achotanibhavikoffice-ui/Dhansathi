<p align="center">
  <h1 align="center">🌾 DhanSathi — Smart Farming & Financial Companion</h1>
  <p align="center">
    <em>An AI-powered Android app that empowers Indian farmers with government scheme eligibility, crop guidance, income analysis, and financial tracking — all in their own language.</em>
  </p>
  <p align="center">
    <img src="https://img.shields.io/badge/Platform-Android-3DDC84?logo=android&logoColor=white" alt="Android">
    <img src="https://img.shields.io/badge/Language-Kotlin-7F52FF?logo=kotlin&logoColor=white" alt="Kotlin">
    <img src="https://img.shields.io/badge/UI-Jetpack%20Compose-4285F4?logo=jetpackcompose&logoColor=white" alt="Jetpack Compose">
    <img src="https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
    <img src="https://img.shields.io/badge/AI-Groq%20LLaMA%203.3-FF6F00?logo=meta&logoColor=white" alt="Groq AI">
    <a href="https://huggingface.co/spaces/achotanibhavikoffice-ui/dhansathi"><img src="https://img.shields.io/badge/Live%20Demo-Hugging%20Face%20Spaces-FFD21E?logo=huggingface&logoColor=black" alt="Live Demo on Hugging Face"></a>
    <a href="https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7670799"><img src="https://img.shields.io/badge/SSRN-Preprint%207670799-blue" alt="SSRN: 7670799"></a>
    <img src="https://img.shields.io/badge/Data%20%26%20Knowledge%20Engineering%20(Q1)-DATAK--D--26--02791-FF6C00" alt="Submitted to Data & Knowledge Engineering (Elsevier, Q1 Scopus; ID: DATAK-D-26-02791)">
    <a href="https://orcid.org/0009-0006-3098-6175"><img src="https://img.shields.io/badge/ORCID-0009--0006--3098--6175-A6CE39?logo=orcid&logoColor=white" alt="ORCID: 0009-0006-3098-6175"></a>
    <img src="https://img.shields.io/badge/Database-Firebase-FFCA28?logo=firebase&logoColor=black" alt="Firebase">
    <img src="https://img.shields.io/badge/Local%20DB-Room-00796B" alt="Room">
    <a href="https://github.com/achotanibhavikoffice-ui/Dhansathi/actions/workflows/ci.yml"><img src="https://github.com/achotanibhavikoffice-ui/Dhansathi/actions/workflows/ci.yml/badge.svg" alt="DhanSathi CI"></a>
  </p>
</p>

> ### ⚡ 2-Click Interactive Agri-AI Demo & RAG Architecture Showcase
> **Direct Cloud Webapp:** [![Open in Spaces](https://huggingface.co/datasets/huggingface/badges/resolve/main/open-in-hf-spaces-md.svg)](https://huggingface.co/spaces/achotanibhavikoffice-ui/dhansathi)  
> *Live in browser: Test multilingual voice/text advisory (English, Hindi, Marathi), real-time statutory scheme eligibility parsing, and grounded crop economics powered by Groq LLaMA 3.3 70B without device setup.*
>
> ```text
> ┌────────────────────────────────────────────────────────────────────────────────────────────────────────┐
> │ [DHANSATHI MULTILINGUAL PIPELINE] Regional Input: "सोयाबीन पिकावर पिवळा मोझॅक रोगाचा प्रादुर्भाव आहे" │
> ├────────────────────────────────────────────────────────────────────────────────────────────────────────┤
> │ [Stage 1: Offline Edge CRUD]  Room SQLite Ingest: 4.2ms │ LWW Firestore Conflict Resolution: 0 Drift   │
> │ [Stage 2: Groq LLaMA 3.3 70B] RAG Grounding Across 10 Crops │ Latency: 482–740ms │ Strict Pydantic JSON│
> │ [Stage 3: Statutory Gate]     PM-KISAN / MahaDBT Subsidies Checked │ Rule Agreement: 100% (0 False Rej)│
> └────────────────────────────────────────────────────────────────────────────────────────────────────────┘
> ```
> **1-Click Local Run:** `uvicorn server.main:app --port 8000` | **Run Tests:** `python -m pytest server/tests/test_api.py -v` | **Cloud Demo:** [Hugging Face Spaces](https://huggingface.co/spaces/achotanibhavikoffice-ui/dhansathi)

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Architecture](#-architecture) *(see also [ARCHITECTURE.md](ARCHITECTURE.md))*
- [Tech Stack](#-tech-stack)
- [Backend API Documentation](#-backend-api-documentation)
- [Data Sources](#-data-sources)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Android App Setup](#android-app-setup)
  - [Backend Server Setup](#backend-server-setup)
- [Environment Variables](#-environment-variables)
- [Deployment](#-deployment)
- [Multilingual Support](#-multilingual-support)
- [Research Manuscript & Citation](#-research-manuscript--citation)
- [License](#-license)

---

## 📂 Repository Layout

- [`app/`](./app/) — Android Kotlin + Jetpack Compose client (`Room` SQLite WAL persistence, integer-paise DAOs, Retrofit `ApiClient.kt`, and `WorkManager` clock-skew-normalized `LwwSyncWorker.kt`).
- [`server/`](./server/) — Asynchronous FastAPI contract gateway (`main.py`, strict Pydantic v2 `schemas.py` with 1-retry diagnostic repair, deterministic statutory `rule_engine.py`, Hybrid RRF `rag_retriever.py`, SQLite WAL `storage.py`, and automated `tests/test_api.py`).
- [`demo/`](./demo/) — Standalone Streamlit interactive web showcase (`streamlit_app.py`).
- [`benchmarks/`](./benchmarks/) — Deterministic (`seed=42`) evaluation harness (`run_benchmarks.py`), structured corpora (`data/schemes.json`, `data/crop_data.csv`, `data/navigation_kb.json`), and raw logs (`benchmark_results.json`).
- [`paper/`](./paper/) — LaTeX research manuscript (`main.tex`, `references.bib`, and vector benchmark figures).

## 🌟 Overview

**DhanSathi** (meaning *"Wealth Companion"*) is a full-stack mobile application built to serve Indian farmers — especially those in rural Maharashtra. It combines **AI-driven agricultural advisory**, **government scheme discovery**, **seasonal income planning**, and **day-to-day financial tracking** into a single, easy-to-use Android app with multilingual support (English, Hindi, and Marathi).

The app connects to a **FastAPI backend** powered by **Groq's LLaMA 3.3 70B** model for intelligent, context-aware responses, and uses **Firebase** for authentication, cloud storage, and push notifications with **Room** for offline-first local data persistence.

---

## ✨ Key Features

### 🔐 Authentication & User Management
- **Phone-based OTP Authentication** via Firebase Auth
- **User Profile Management** — name, state, land holding, crops grown, income level
- **Session Management** with automatic lifecycle tracking
- **Google Sign-In** support

### 🏠 Dashboard
- Centralized overview of farm activities, income summary, and quick actions
- Quick-access navigation to all major features
- Real-time status cards and summary widgets

### 🌱 Farm Guidance (AI-Powered)
- **Crop-specific advice** powered by LLaMA 3.3 AI model
- **Yield Prediction** — estimated output based on land size and crop data
- **Cost Estimation** — total cultivation cost breakdown
- **Price Prediction** — expected market selling price
- **Profit Estimation** — projected profit with best/worst case scenarios
- **Risk Analysis** — potential threats and mitigation strategies
- **Step-by-Step Roadmap** — planting-to-harvest guidance
- Supports **10 major Maharashtra crops**: Cotton, Sugarcane, Onion, Tur, Gram, Maize, Soybean, Groundnut, Jowar, and Pomegranate

### 🏛️ Government Schemes Eligibility Checker
- Automatically checks farmer eligibility against **7+ government schemes**:
  - PM-KISAN (₹6,000/year direct benefit)
  - PMFBY (Crop Insurance)
  - Maharashtra Farm Pond Subsidy
  - Micro Irrigation / Drip Subsidy (PMKSY)
  - Agricultural Mechanization Subsidy
  - Interest Subvention on Crop Loans
  - Maharashtra Horticulture & Onion Storage Support
- Shows **required documents**, **application links**, and **AI-generated eligibility justifications**

### 📊 Seasonal Income Analysis
- Analyzes **irregular & seasonal income patterns** for farmers
- **Monthly income predictions** based on source seasonality
- **Safe spending limits** calculated per month
- **Recommended savings** strategy
- **AI-generated insights** on income seasonality and financial planning
- Month-by-month savings roadmap with surplus/deficit flagging

### 💰 Cash Diary (Track Money)
- **Record income & expenses** with categories (Farm Income, Daily Wage, Food & Grocery, Transport, Medical, Education, Utilities, etc.)
- Track **total income, total expenses, and balance**
- **Voice-based transaction entry** — speak naturally to log transactions (e.g., "Sold vegetables for 500 rupees today")
- AI-powered **voice transaction parsing** in English, Hindi, and Marathi
- Delete transactions
- Cloud-synced to Firebase with offline Room support

### 📈 Analytics Dashboard
- Visual charts and breakdowns of financial data
- Income vs Expense trends
- Category-wise spending analysis

### 🤖 AI Saathi (Chatbot)
- **Bilingual chatbot** (English + Marathi) for farming guidance
- Context-aware responses on crops, schemes, financial advice
- **Smart follow-up suggestions** based on conversation topics
- Powered by Groq LLaMA 3.3 70B Versatile model

### 🧭 Navigation Assistant
- AI-powered **in-app navigation chatbot** to help users find features
- Knowledge-base driven with page descriptions and common actions
- Suggests relevant pages and auto-navigates

### 🎤 Voice Input
- **Speech-to-Text** for hands-free interaction
- Voice commands for transaction logging
- Multi-language voice recognition (English, Hindi, Marathi)

### 📚 Learning Center
- Educational content about modern farming techniques
- Tutorials, articles, and guides on government programs

### 🎫 Support Tickets System
- **Create support tickets** for issues and queries
- Track ticket status (Open, In Progress, Resolved, Closed)
- View all user tickets with priority and category tagging
- Admin dashboard for managing all tickets

### 🔔 Notifications
- **Firebase Cloud Messaging (FCM)** for push notifications
- **Notification Scheduler** for periodic reminders
- Configurable **notification preferences**

### 📤 Data Export
- Export financial and farm data for record-keeping

### ⚙️ Settings & Preferences
- Language settings
- Voice settings
- Theme preferences
- DataStore-based persistent preferences

---

## 🏗 Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     ANDROID APP (Kotlin)                     │
│                                                              │
│  ┌──────────┐  ┌──────────────┐  ┌────────────────────────┐ │
│  │  Screens  │  │  ViewModels  │  │     Navigation Graph   │ │
│  │ (Compose) │──│  (State Mgmt)│──│  (Jetpack Navigation)  │ │
│  └──────────┘  └──────────────┘  └────────────────────────┘ │
│        │                │                                    │
│  ┌─────┴────────────────┴──────────────────────────────────┐ │
│  │                    DATA LAYER                           │ │
│  │  ┌────────────┐  ┌──────────┐  ┌───────────────────┐   │ │
│  │  │ Repositories│  │ Room DB  │  │  DataStore Prefs  │   │ │
│  │  └──────┬─────┘  └────┬─────┘  └───────────────────┘   │ │
│  │         │              │                                 │ │
│  │  ┌──────┴──────┐  ┌───┴────┐                            │ │
│  │  │  Retrofit   │  │  DAOs  │                            │ │
│  │  │  API Client │  │        │                            │ │
│  │  └──────┬──────┘  └────────┘                            │ │
│  └─────────┼───────────────────────────────────────────────┘ │
│            │                                                  │
│  ┌─────────┴──────────────────────────────────────────────┐  │
│  │               SERVICES                                  │  │
│  │  Firebase Messaging · Notification Scheduler            │  │
│  │  Session Manager · Sync Manager                         │  │
│  └─────────────────────────────────────────────────────────┘  │
└──────────────────────────┬───────────────────────────────────┘
                           │ HTTPS (Retrofit)
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                  FASTAPI BACKEND (Python)                     │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  Endpoints:                                            │  │
│  │  /schemes · /farm-help · /seasonal-income · /chat      │  │
│  │  /navigation-chat · /profile · /transactions           │  │
│  │  /parse-voice-transaction · /tickets                   │  │
│  │  /voice-input · /voice-output                          │  │
│  └───────────────────────┬────────────────────────────────┘  │
│                          │                                    │
│  ┌───────────────┐  ┌────┴──────┐  ┌──────────────────────┐ │
│  │  Groq LLM     │  │ Firebase  │  │  CSV/JSON            │ │
│  │  (LLaMA 3.3)  │  │ Firestore │  │  Data Files          │ │
│  └───────────────┘  └───────────┘  └──────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

---

## 🛠 Tech Stack

### Android App (Frontend)
| Technology | Purpose |
|---|---|
| **Kotlin** | Primary language |
| **Jetpack Compose** | Declarative UI framework |
| **Material 3** | Design system |
| **Navigation Compose** | Screen-to-screen navigation |
| **Firebase Auth** | Phone OTP authentication |
| **Firebase Firestore** | Cloud database |
| **Firebase Cloud Messaging** | Push notifications |
| **Room Database** | Local offline storage |
| **Retrofit + Gson** | REST API communication |
| **OkHttp** | HTTP client with logging |
| **DataStore Preferences** | Local key-value storage |
| **WorkManager** | Background sync tasks |
| **Google Play Services Auth** | Google Sign-In |

### Backend Server
| Technology | Purpose |
|---|---|
| **Python 3.10+** | Server language |
| **FastAPI** | REST API framework |
| **Uvicorn** | ASGI server |
| **LangChain** | LLM orchestration framework |
| **Groq (LLaMA 3.3 70B)** | AI model for intelligent responses |
| **Firebase Admin SDK** | Server-side Firestore access |
| **Pandas** | Crop data processing |
| **Pydantic** | Request/response validation |
| **SpeechRecognition** | Speech-to-text processing |
| **pyttsx3 / gTTS** | Text-to-speech generation |

---


## 🔌 Backend API Documentation

Base URL: `http://localhost:8000`

### Health Check
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | API health check and endpoint listing |

### User Profile
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/profile` | Create or update user profile |
| `GET` | `/profile/{user_id}` | Retrieve user profile |

### Government Schemes
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/schemes` | Check scheme eligibility based on farmer info |

### Farm Guidance
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/farm-help` | Get AI-powered crop analysis, yield predictions, cost estimates, profit projections, risk analysis, and step-by-step roadmap |

### Seasonal Income
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/seasonal-income` | Analyze seasonal income patterns with savings recommendations |

### AI Chatbot
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/chat` | General farming chatbot (bilingual) |
| `POST` | `/navigation-chat` | Navigation assistant chatbot |

### Transactions & Offline LWW Sync
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/transactions` | Add or upsert a transaction (integer-paise precision) |
| `GET` | `/transactions/{user_id}` | Get user transactions and exact paise balance summary |
| `DELETE` | `/transactions/{transaction_id}` | Delete a transaction |
| `POST` | `/sync/lww` | Reconcile offline WorkManager batch via skew-normalized LWW + UUID upserts |

### Voice
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/voice-input` | Convert speech to text |
| `POST` | `/voice-output` | Convert text to speech |
| `POST` | `/parse-voice-transaction` | Parse voice input into structured transaction |

### Support Tickets
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/tickets` | Create a support ticket |
| `GET` | `/tickets/{user_id}` | Get user's tickets |
| `GET` | `/tickets/admin/all` | Get all tickets (admin) |

---

## 📊 Data Sources

### Crop Database (`crop_data.csv`)
Contains detailed data for **10 major Maharashtra crops**:

| Crop | Region | Season |
|------|--------|--------|
| Cotton (BT) | Vidarbha/Marathwada | Kharif |
| Sugarcane | Western Maharashtra | Annual |
| Onion (Red/Nashik) | Nashik | Rabi/Zaid |
| Tur (Arhar) | Marathwada/Khandesh | Kharif |
| Gram (Chana) | Vidarbha/Rainfed | Rabi |
| Maize | Central Maharashtra | Kharif |
| Soybean | Marathwada | Kharif |
| Groundnut | Western Maharashtra | Kharif/Rabi |
| Jowar (Sorghum) | Marathwada | Kharif/Rabi |
| Pomegranate | Nashik | Perennial |

Each crop entry includes: yield per acre, cultivation cost, MSP 2025, market price range, sowing/harvest months, irrigation needs, water requirements, and risk factors.

### Government Schemes (`schemes.json`)
7 central and state-level agricultural schemes with eligibility rules, benefits, required documents, and application links.

### Navigation Knowledge Base (`navigation_kb.json`)
14 page definitions with descriptions, features, and paths for the AI navigation assistant.

---

## 🚀 Getting Started

### Prerequisites

- **Android Studio** Hedgehog (2023.1.1) or later
- **JDK 11** or higher
- **Android SDK 35** (compileSdk) with minSdk 24
- **Python 3.10+**
- **Groq API Key** (free at [console.groq.com](https://console.groq.com))
- **Firebase Project** with Authentication (Phone) and Firestore enabled

### Android App Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/achotanibhavikoffice-ui/Dhansathi.git
   cd Dhansathi
   ```

2. **Open in Android Studio**
   - File → Open → Select the root `Dhansathi` directory (`settings.gradle.kts` includes `:app`)

3. **Configure API Base URL & Optional Firebase**
   - Default emulator backend URL (`http://10.0.2.2:8000/`) is configured in `app/build.gradle.kts` and consumed by `app/src/main/java/com/dhansathi/data/remote/ApiClient.kt`
   - Optional: Place `google-services.json` in `app/` if connecting live Firebase Auth / FCM

4. **Build & Run**
   ```bash
   ./gradlew assembleDebug
   ```
   Or click ▶️ Run in Android Studio targeting an emulator or physical device (API 24+).

### Backend Server & Test Suite Setup

1. **Create virtual environment & install dependencies**
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Linux/Mac
   .venv\Scripts\activate           # Windows
   pip install -r server/requirements.txt
   ```

2. **Configure optional Groq LLM environment variable**
   ```bash
   # Optional: Create .env file for live Groq LPU Llama 3.3 70B summarization
   # (All deterministic gates, RAG retrieval, and tests run offline without API keys)
   GROQ_API_KEY=your_groq_api_key_here
   ```

3. **Run automated integration & invariant test suite (`IS-1`–`IS-6`)**
   ```bash
   python -m pytest server/tests/test_api.py -v
   ```

4. **Start the FastAPI server**
   ```bash
   uvicorn server.main:app --host 0.0.0.0 --port 8000 --reload
   ```

5. **Verify**
   - Open `http://localhost:8000` — returns health status, clock-skew `server_time_ms`, and endpoint catalog
   - Interactive docs at `http://localhost:8000/docs` (Swagger UI)

---

## 🔑 Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GROQ_API_KEY` | API key from [Groq Console](https://console.groq.com) for LLaMA 3.3 access | ✅ Yes |

---

## 🚢 Deployment

### Backend Deployment

The backend includes a `Procfile` for easy deployment to platforms like **Heroku**, **Render**, or **Railway**:

```
web: uvicorn main:app --host 0.0.0.0 --port $PORT
```

**Deploy to Render:**
1. Push the `server/` directory to a Git repository
2. Create a new Web Service on [Render](https://render.com)
3. Set the build command: `pip install -r requirements.txt`
4. Set the start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Add `GROQ_API_KEY` as an environment variable

### Android APK Build
```bash
cd myminiproject
./gradlew assembleRelease
```
The APK will be available at `app/build/outputs/apk/release/`.

---

## 🌐 Multilingual Support

DhanSathi supports three languages across the app and AI responses:

| Language | Code | Coverage |
|----------|------|----------|
| 🇬🇧 English | `english` | Full — all features and AI responses |
| 🇮🇳 Hindi | `hindi` | AI responses, farm guidance, schemes, income analysis |
| 🇮🇳 Marathi | `marathi` | AI responses, chatbot, schemes data, voice transaction parsing |

The AI chatbot automatically provides **bilingual responses** (English + Marathi) for maximum accessibility. Voice transaction parsing supports natural language input in all three languages.

---

## 📄 Research Manuscript & Citation

DhanSathi is an academic research and software engineering initiative developed by **Bhavik Achotani** (*Department of Information Technology, Thadomal Shahani Engineering College, University of Mumbai*).

- **Target Journal Submission:** Submitted to *Data & Knowledge Engineering* (Elsevier, **Q1 Scopus**; Manuscript ID: **`DATAK-D-26-02791`**)
- **Research Manuscript (SSRN Preprint):** [https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7670799](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7670799)
- **Reproducible Evaluation Suite (`seed=42`):** [`benchmarks/run_benchmarks.py`](./benchmarks/run_benchmarks.py) | Raw Logs: [`benchmarks/benchmark_results.json`](./benchmarks/benchmark_results.json) | Domain Corpora: [`benchmarks/data/`](./benchmarks/data/)
- **Author ORCID:** [https://orcid.org/0009-0006-3098-6175](https://orcid.org/0009-0006-3098-6175)

### Citation

If you use DhanSathi's offline-first architecture, bilingual pipeline, or deterministic RAG design in your research, please cite:

```bibtex
@article{achotani2026dhansathi,
  author    = {Achotani, Bhavik Mahesh},
  author+an = {1=orcid:0009-0006-3098-6175},
  title     = {DhanSathi: Offline-First Multilingual Retrieval-Augmented Generation, Deterministic Welfare Rule Gating, and Clock-Skew-Bounded Synchronization for Rural Decision Support},
  journal   = {SSRN Electronic Journal},
  year      = {2026},
  doi       = {10.2139/ssrn.7670799},
  url       = {https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7670799}
}
```

---

## 📄 License

This project is built for academic and educational purposes.

---

<p align="center">
  <strong>🌾 Empowering Farmers, One App at a Time 🌾</strong>
</p>
