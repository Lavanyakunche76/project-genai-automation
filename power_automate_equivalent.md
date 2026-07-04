# Power Automate Equivalent — Architecture Note

**Author:** Lavanya Kunche

This project is implemented in Python (for portability and to run in this
GitHub repo without licensed software), but it's deliberately structured to
map 1:1 onto a **Microsoft Power Automate** flow, since the JD lists Power
Platform as a core tool. This document is the translation layer — it's what
I'd actually build if deploying this inside an org with Power Platform
licensing.

## Flow: "Finance Document Auto-Triage"

| Step in this repo | Power Automate equivalent |
|---|---|
| New document arrives (`data/unstructured_documents.json`) | **Trigger:** "When a new email arrives" (Outlook connector) or "When a file is created" (SharePoint connector) |
| `llm_processor.classify_document()` | **Action:** HTTP connector calling the Azure OpenAI / Claude API connector, or the built-in "AI Builder — Category classification" action |
| `llm_processor.extract_fields()` | **Action:** AI Builder "Extract information from text" or a custom HTTP action with the same JSON-schema prompt |
| SQL reconciliation queries (`sql_queries.sql`) | **Action:** SQL Server connector running the same queries against the finance database |
| Routing exceptions by department | **Action:** Condition/Switch control, then "Assign to queue" via Power Apps or Teams notification |
| `logs/run_log.json` audit trail | **Action:** "Add a row" to a SharePoint/Dataverse audit log table, for governance traceability |
| Dashboard (`dashboard/`) | **Power BI** report connected directly to the same Dataverse/SQL tables, refreshed on a schedule |

## Why build it in Python first
- Runs anywhere (no Power Platform license needed to demo on GitHub)
- Easier to unit test the LLM prompts and SQL logic in isolation
- The same HTTP-based logic can be lifted almost directly into a Power
  Automate custom connector once the org's Power Platform environment is available

## Governance note
Every classification and extraction call is designed to be logged with its
confidence/label, not just its final decision — the same requirement a real
Power Automate flow would need to satisfy internal audit and AI-governance
review before being promoted from pilot to production.
