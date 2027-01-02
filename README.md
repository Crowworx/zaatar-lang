# ZaatarLang 3.0 🌿

A professional English programming language by **Crowworx** for programs, websites, games, APIs and automation. Source files use the `.zt` extension. Arabic syntax from earlier versions still works.

## Download & install (like Python)
1. Download **ZaatarLang-3.1.0-Windows.zip** and extract it.
2. Double-click **`INSTALL-ZaatarLang.bat`**. It installs to `%LOCALAPPDATA%\Programs\ZaatarLang`, adds `zaatar` to PATH, associates `.zt` files, and adds a Start Menu shortcut. No admin needed.
3. Open a **new** terminal and run `zaatar --version`, `zaatar repl`, or `zaatar run examples\main.zt`. Double-clicking any `.zt` file also runs it.
4. Uninstall anytime with `UNINSTALL-ZaatarLang.bat` in the install folder.

Want a single-file **ZaatarLang-Setup.exe** to share like python.org? Double-click **`BUILD-EXE-INSTALLER.bat`** once on Windows: it builds a standalone `zaatar.exe` (users won't need Python) and packages it with Inno Setup into `dist-installer\ZaatarLang-Setup.exe`.

## Quick start
- `RUN-ZAATAR.bat` — run `examples/main.zt`
- `RUN-WEBSITE.bat` — start the website example at `http://127.0.0.1:8080`
- `RUN-APP.bat` — desktop app example
- `RUN-GAME.bat` — arrow-key game example

CLI:
```text
python zaatar.py run examples/main.zt
python zaatar.py check examples/main.zt
python zaatar.py repl
python zaatar.py --version
```

## Language tour
```text
// comments start with //
print "Hello 🌿"
let owner = "Crowworx"
let games = ["Zaatar Race", "Snow Sniper"]
push(games, "New Game")
for game in games:
    print "- " + game

let player = {name: "Crowworx", score: 90}
player.score += 10

for i from 1 to 10:
    if i == 3:
        continue
    print i

let double = fn(x) => x * 2

func grade(score):
    if score >= 90:
        return "Legendary"
    elif score >= 70:
        return "Great"
    else:
        return "Keep going"

match player.score:
    case 100:
        print "Perfect 🏆"
    default:
        print "Keep playing"

class Car:
    func init(name, speed):
        self.name = name
        self.speed = speed
    func nitro():
        self.speed += 50
        return self.speed

try:
    print 10 / 0
catch error:
    print "Caught: " + error
```

## Build real things
- **Websites & APIs:** `serve(8080, handler)`, request `path/method/data`, `page`, `card`, `heading`, `paragraph`, `link_button`, `image`, `search_box`; return a map for automatic JSON.
- **Desktop apps:** `app`, `label`, `button`, `entry`, `value`, `set_text`, `run_app`.
- **Games:** `window`, `rect`, `circle`, `draw_text`, `key("left")`, `game_loop(frame)`.
- **Data:** lists, maps, SQLite (`db_open`, `db_exec`, `query`), files, JSON, `fetch(url)`, dates and random.
- **Modules:** `import "tools.zt"`.

## Scale
Tested with a generated **10,000-line** program (ran in about 0.23s here), recursive `fib(20)`, and a 200,000-iteration loop. Run the test suite with `python tests/run_tests.py`.

## Editor support
`vscode-zaatar/` contains a VS Code extension skeleton with `.zt` syntax highlighting.

## Roadmap
Package manager, larger standard library, native Rust interpreter, and standalone executables.

Made by Crowworx

## For AI agents

Like Blood, ZaatarLang ships its docs inside the tool so agents never guess:

```
zaatar guide ai
zaatar new my-app
zaatar check my-app/main.zt --json
zaatar effects my-app/main.zt --json
zaatar run my-app/main.zt
```

See `AGENTS.md`, `SKILL.md`, `llms.txt` and `SECURITY.md`.
