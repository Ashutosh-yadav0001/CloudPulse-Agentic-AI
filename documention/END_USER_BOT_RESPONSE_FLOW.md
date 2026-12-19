# Emma: end-user bot answer flow

This diagram shows only the employee-facing answer journey. It uses the project's React/Vite chat UI and Jina/fallback reranking rather than the generic Streamlit and FlashRank labels in the reference diagram.

```mermaid
flowchart TD
    User((Employee)) --> UI["Emma end-user chat<br/>React UI"]
    UI --> API[FastAPI /query API]
    API --> Guard{Safety and PII guardrails}

    Guard -->|Blocked or risky| SafeResponse["Safe response<br/>and human-security handoff"]
    SafeResponse --> UI
    Guard -->|Pass| Planner{"Planner node<br/>What kind of request is this?"}

    Planner -->|Conversational| Responder[Responder node]
    Planner -->|Needs more detail| Clarify[Ask one clarifying question]
    Clarify --> UI
    Planner -->|Technical SOP request| Retriever["Retriever node<br/>Approved SOPs: pgvector + BM25"]

    Retriever -->|No approved answer| Handoff[Offer human-support handoff]
    Handoff --> UI
    Retriever --> Reranker["Jina reranker<br/>Top relevant SOPs"]
    Reranker --> Responder

    Responder --> Answer["Grounded answer<br/>Step-by-step guidance + KB sources"]
    Answer --> UI
    Responder -.-> Memory[("LangGraph MemorySaver<br/>Thread conversation context")]

    classDef entry fill:#dbeafe,stroke:#2563eb,stroke-width:2px
    classDef protection fill:#fee2e2,stroke:#dc2626,stroke-width:2px
    classDef decision fill:#fef3c7,stroke:#d97706,stroke-width:2px
    classDef ai fill:#ecfdf5,stroke:#059669,stroke-width:2px
    classDef outcome fill:#dcfce7,stroke:#16a34a,stroke-width:2px
    classDef data fill:#f5f3ff,stroke:#7c3aed,stroke-width:2px

    class User,UI,API entry
    class Guard,SafeResponse protection
    class Planner decision
    class Retriever,Reranker,Responder,Clarify ai
    class Answer,Handoff outcome
    class Memory data
```


