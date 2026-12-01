# DhanSathi System Architecture

DhanSathi is an offline-first, multilingual (English, Hindi, Marathi) smart farming and financial companion designed for rural Android devices with intermittent connectivity.

## End-to-End Architecture

```mermaid
flowchart TB
    subgraph Android["Android Client (Kotlin + Jetpack Compose)"]
        UI[Compose Screens & Multilingual Voice UI<br/>EN / HI / MR]
        VM[ViewModels & Navigation Compose]
        ROOM[(Room SQLite Local DB)]
        DS[(DataStore Preferences)]
        SYNC[WorkManager Background Sync]
        RETRO[Retrofit + OkHttp Client]
    end

    subgraph Cloud["Backend & Cloud Services"]
        API[FastAPI Server<br/>/schemes · /farm-help · /seasonal-income · /chat]
        RAG[Deterministic RAG Scheme Evaluator<br/>PM-KISAN · PMFBY · PMKSY · State Subsidies]
        LLM[Groq LLaMA 3.3 70B Versatile]
        FB[(Firebase Auth · Firestore · FCM)]
    end

    UI --> VM
    VM --> ROOM
    VM --> DS
    VM --> RETRO
    ROOM <--> SYNC
    SYNC <-->|When Online| FB
    RETRO <-->|HTTPS JSON| API
    API --> RAG
    API --> LLM
    API <--> FB
```

## Offline-First Data Flow

```mermaid
sequenceDiagram
    autonumber
    actor Farmer
    participant App as Android Compose UI
    participant Room as Room Local DB
    participant Sync as WorkManager Sync
    participant API as FastAPI + Deterministic RAG

    Farmer->>App: Log voice/manual cash diary entry or check scheme eligibility
    App->>Room: Persist locally immediately (zero connectivity required)
    Room-->>App: Confirm instant UI update
    alt Network Available
        App->>API: Evaluate scheme rules & crop guidance
        API-->>App: Multilingual advisory + deterministic eligibility breakdown
        Sync->>API: Reconcile pending offline transactions
    else Offline Mode
        Sync-->>Room: Queue delta for deferred sync when network returns
    end
```
