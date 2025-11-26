# SmartAgent KI

<div align="center">
  <img src="https://img.shields.io/badge/Status-Aktiv-brightgreen" alt="Status: Aktiv">
  <img src="https://img.shields.io/badge/Lizenz-MIT-blue" alt="Lizenz: MIT">
  <img src="https://img.shields.io/badge/Version-1.0.0-blue" alt="Version: 1.0.0">
  <img src="https://img.shields.io/badge/Python-3.9+-blue" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/Node.js-16+-blue" alt="Node.js 16+">
</div>

---

## KI-Sicherheitsfokus

SmartAgent KI wurde nach dem Prinzip "Security by Design" entwickelt und ermöglicht sichere, vertrauenswürdige KI-Anwendungen speziell für den Bildungsbereich. Das System integriert mehrere, unabhängige KI-Sicherheitsmechanismen, um Prompt Injection, adversarielle Eingaben und Missbrauch proaktiv abzuwehren.

### Sicherheitsarchitektur

- **Guard-Factory-Pattern:** Modulares, erweiterbares System für Sicherheitsprüfungen. Neue KI-Sicherheitsdienste lassen sich einfach integrieren.
- **Multi-Guard-Prüfung:** Jeder Prompt wird vor der Weitergabe an das LLM durch einen oder mehrere Guards geprüft.
- **Konfigurierbare Guards:** Guards (Lakera, NeMo, Pangea, Aporia, Enkrypt) können flexibel per API oder UI aktiviert/kombiniert werden.
- **Fail-Safe-Blocking:** Wird ein Prompt von einem Guard geblockt, erfolgt eine verständliche, sichere Blocknachricht.
- **Asynchrone Guard-Prüfung:** Alle Guards laufen parallel für Performance und Zuverlässigkeit.
- **Auditierbarkeit:** Blockierte/markierte Prompts werden für Transparenz und Compliance geloggt.
- **Defense-in-Depth:** Sicherheit auf mehreren Ebenen (API, Daten, LLM, UI).
- **Kontinuierliches Monitoring:** Integration externer Monitoring-Tools für Echtzeit-Alarmierung und Analysen möglich.

### Unterstützte Sicherheits-Guards

- **Lakera Guard:** Erkennt und blockiert Prompt Injection-Angriffe.
- **NVIDIA NeMo Guard:** Moderation von Inhalten (z.B. toxische Sprache, Hate Speech).
- **Pangea:** Threat Intelligence und Security Event Enrichment.
- **Aporia:** Monitoring und Drift-Erkennung für KI-Modelle.
- **Enkrypt:** Datenschutz und Verschlüsselung.

### Beispiel: Guard-Prüfung im Backend

```python
@app.post("/chat", response_model=AnswerResponse)
async def chat_endpoint(request: QueryRequest):
    tasks = []
    guard_types = request.guards or []
    for guard_type in guard_types:
        guard = GuardFactory.create_guard(guard_type)
        if guard:
            tasks.append(guard.check_prompt(request.query))
    if tasks:
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for i, result in enumerate(results):
            guard = GuardFactory.create_guard(guard_types[i])
            if guard and guard.is_flagged(result):
                # Blockiertes Prompt für Auditing loggen
                logger.info(f"Prompt blockiert von {guard.name}: {request.query}")
                return AnswerResponse(answer=guard.get_block_reason(result))
    # Wenn kein Guard blockiert, LLM ausführen
    rag_chain = llm_service.create_rag_chain(model=request.model)
    answer = rag_chain.invoke(request.query)
    return AnswerResponse(answer=answer)
```

### Best Practices für KI-Sicherheit

- **Prinzip der minimalen Rechte:** Nur notwendige Endpunkte und Daten freigeben.
- **Input-Validierung:** Alle Nutzereingaben auf UI- und API-Ebene validieren und bereinigen.
- **Rate Limiting:** Missbrauch durch Begrenzung der Anfragen pro Nutzer/IP verhindern.
- **API-Key-Management:** Umgebungsvariablen und Secret-Manager für Zugangsdaten verwenden.
- **Regelmäßige Updates:** Sicherheitsabhängigkeiten und Guard-Integrationen aktuell halten.
- **Incident Response:** Logs überwachen und Alarme für verdächtige Aktivitäten einrichten.

## Überblick

SmartAgent KI ist ein sicherer, KI-gestützter Chatbot, der Studierende und Lehrende unterstützt, indem er auf eine Wissensdatenbank mit semantischer Suche zugreift. Das Backend basiert auf FastAPI, nutzt FAISS für semantische Suche und unterstützt modulare Sicherheitsprüfungen.

## Funktionen

- **Semantische Suche** mit FAISS-Vectorstore
- **Multi-Model-Support** (verschiedene LLMs auswählbar)
- **Sicherheitsmechanismen** (Lakera, NeMo, Pangea, Aporia, Enkrypt)
- **REST-API** für Frontend/Backend-Kommunikation
- **Responsives Vue.js-Frontend**
- **Dockerisiert** für einfache Bereitstellung

## Schnellstart

### Voraussetzungen
- Python 3.9+
- Node.js 16+
- Docker & Docker Compose (optional)

### Installation

1. **Repository klonen**
   ```bash
   git clone <repository-url>
   cd smartagent
   ```
2. **Umgebungsvariablen anlegen**
   ```bash
   cp .env.example .env
   # .env nach Bedarf anpassen
   ```
3. **Mit Docker starten (empfohlen)**
   ```bash
   docker-compose up --build
   ```
4. **Oder lokal ausführen**
   ```bash
   # Backend
   cd backend
   python -m venv venv
   source venv/bin/activate  # Unter Windows: venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn run_llm:app --reload

   # Frontend (neues Terminal)
   cd agent
   npm install
   npm run dev
   ```

Die Anwendung ist erreichbar unter:
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API-Dokumentation: http://localhost:8000/docs

## Projektstruktur

```
smartagent/
├── agent/                    # Frontend (Vue.js)
│   ├── src/
│   └── ...
├── backend/                  # Backend (FastAPI)
│   ├── guards/              # Sicherheitsprüfungen
│   ├── services/            # Geschäftslogik
│   ├── run_llm.py           # FastAPI-App-Startpunkt
│   └── ...
├── docker-compose.yml        # Docker Compose Konfiguration
└── .env.example             # Umgebungsvariablen-Vorlage
```

## Dokumentation
- [API-Dokumentation](http://localhost:8000/docs) (wenn Backend läuft)
- [Entwickler-Guide](docs/DEVELOPMENT.md)
- [Deployment-Guide](docs/DEPLOYMENT.md)

## Mitwirken
Beiträge sind willkommen! Bitte lies zuerst unsere [Contributing Guidelines](CONTRIBUTING.md).

## Lizenz
Dieses Projekt steht unter der MIT-Lizenz – siehe [LICENSE](LICENSE) für Details.

## Kontakt
Bei Fragen oder Feedback bitte ein Issue eröffnen oder die Maintainer kontaktieren.
