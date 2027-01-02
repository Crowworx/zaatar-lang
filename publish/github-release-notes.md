# ZaatarLang 3.1.0 🌿

Security + AI-agent release by Crowworx.

## Security
- File/database/import paths cannot escape the project folder.
- `fetch()` reaches public http/https only; private/local addresses blocked, even via redirects.
- Web server: localhost by default, security headers, 1 MB body cap, hidden error details.
- HTML helpers block `javascript:` links and CSS injection; runaway-program guards.

## For AI agents (like Blood)
- `zaatar guide ai|syntax|web|app|game|data|security` - docs inside the tool, offline.
- `zaatar check main.zt --json` - structured errors with line + hint.
- `zaatar effects main.zt --json` - file/network/db/gui use before running.
- `zaatar new my-app` - scaffold with AGENTS.md. SKILL.md and llms.txt included.

## Download
- **ZaatarLang-Setup.exe** - Windows installer. Keep "Add ZaatarLang to PATH" checked.
- **ZaatarLang-3.1.0-Windows.zip** - portable package with full source.

After installing, open a new terminal: `zaatar --version`, `zaatar guide ai`, `zaatar repl`.
