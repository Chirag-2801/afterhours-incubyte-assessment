# Incubyte submission checklist

## Assessment requirements

| Requirement | Status | Included |
| --- | --- | --- |
| Event ticket booking app with authentication, event discovery/search, booking/cancellation, and admin event controls | Complete locally | This repository |
| Backend in an allowed language with database storage | Complete | FastAPI + SQLite |
| React frontend with Tailwind | Complete | React + Tailwind |
| Automated tests and results | Complete locally | `backend/tests/`, `TEST_REPORT.md` |
| Git history with frequent descriptive commits and AI co-author trailers | Partial | Five commits; one honest red/green test cycle is documented. The first application snapshot is AI-assisted; the earlier implementation was not developed through test-first commits. |
| README with setup and AI usage | Complete | `README.md` |
| Screenshots of the running app | Complete | `screenshots/` |
| AI chat records in `prompts/` | Complete to the extent available from Codex | `prompts/Codex-session.json` includes available messages and tool records; passwords are redacted and private internal reasoning is omitted. |
| Fresh repository or source bundle | Complete locally | Git history in this folder and `../chirag-kriplani.bundle` |
| Optional deployed application | Optional, not deployed | No hosting account or destination was provided. |

## Before public deployment

- Change the local demo admin password.
- Set a private `JWT_SECRET` and configure the production database and frontend API URL.
- Use HTTPS and review production security settings.

## Handing it in

Upload `chirag-kriplani.bundle` or the repository folder to the submission destination specified by Incubyte. The assessment PDF provided in this task contains a placeholder upload link, so the actual destination must come from the assessment portal or recruiter. Keep the AI usage disclosure and be prepared to explain the implementation yourself.
