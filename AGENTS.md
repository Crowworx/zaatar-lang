# ZaatarLang - instructions for AI agents

ZaatarLang is a programming language by Crowworx. Files end in `.zt`.
English syntax is primary; Arabic syntax also works.

## Fastest workflow
1. `zaatar guide ai` - offline docs inside the tool (topics: syntax, web, app, game, data, security).
2. `zaatar new my-app` - scaffold with `main.zt` + `AGENTS.md`.
3. Write code, then `zaatar check main.zt --json` - errors return JSON with `line`, `message`, `hint`.
4. `zaatar effects main.zt --json` - see file/network/database/gui/input use before running.
5. `zaatar run main.zt`

## Core syntax
```zt
print "Hello {name}"
let games = ["Zaatar Race"]
push(games, "Snow Sniper")
for game in games:
    print "- " + game
func double(x):
    return x * 2
let triple = fn(x) => x * 3
class Car:
    func init(name):
        self.name = name
```
Blocks use a colon + 4-space indent. No semicolons needed.

## Security rules for generated code
- Files/databases stay inside the project folder; `../` is blocked.
- `fetch()` only reaches public http/https; private/local addresses are blocked.
- SQL values go in parameters: `db_exec("... WHERE name = ?", [name])`.
- Web `serve()` binds localhost by default; expose only behind HTTPS in production.
