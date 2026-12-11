# Test report

Run on 11 Dec 2026 in the local Codex workspace.

| Check | Result |
| --- | --- |
| Backend acceptance suite (`cd backend && .venv/bin/pytest -q`) | Passed: 8 tests |
| Frontend production build (`npm run build`) | Passed: Vite 8.4.2 emitted production assets |
| Dependency audit (`npm audit`) | Passed: 0 vulnerabilities |

The history includes a real red/green regression cycle for inclusive date-range search: the new end-date test failed on the baseline (`[]` instead of `MUM-001`), then passed after storing and comparing normalized UTC timestamps. The other application features are part of the AI-assisted baseline and are not represented as test-first commits.

Backend output:

```text
.......                                                                  [100%]
8 passed in 5.30s
```

Frontend output ended with:

```text
✓ built in 1.29s
```

Dependency audit output:

```text
found 0 vulnerabilities
```

Screenshots were captured from the local app and saved in `screenshots/`.
