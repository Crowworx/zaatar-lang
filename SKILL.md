---
name: zaatarlang
description: Write, check and run ZaatarLang (.zt) programs - websites, desktop apps, games, APIs and scripts by Crowworx.
---

# ZaatarLang skill for AI agents

1. Learn offline: `zaatar guide ai` then `zaatar guide syntax` (also web/app/game/data/security).
2. Scaffold: `zaatar new <name>` creates `main.zt` + `AGENTS.md`.
3. Verify before running: `zaatar check <file.zt> --json` and fix using `line`/`message`/`hint`.
4. Inspect side effects: `zaatar effects <file.zt> --json`.
5. Run: `zaatar run <file.zt>`.

Rules: colon + 4-space indent blocks; `let`, `func`, `class/self/init`, `fn(x) => x*2`,
`for item in list:`, `match/case/default`, `try/catch`. Arabic keywords also work.
Security: project-folder file sandbox, public-only fetch, parameterized SQL.
