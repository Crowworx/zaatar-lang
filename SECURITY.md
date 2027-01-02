# ZaatarLang security

Audited and hardened in 3.1.0.

## Defaults
- **File sandbox:** `read_file`, `write_file`, `append_file`, `file_exists`, `import`
  and `db_open` resolve inside the project folder. `../` traversal and symlink
  escapes are blocked.
- **Network:** `fetch()` allows only public `http://`/`https://`. Private, loopback
  and link-local addresses are blocked, including after redirects. Responses cap at 2 MB.
- **Web server:** `serve()` binds `127.0.0.1` by default, caps request bodies at 1 MB,
  sends CSP / nosniff / frame-deny / no-referrer headers, hides error details and
  the server version. Exposing a non-local host prints a warning; production needs
  HTTPS and a real reverse proxy.
- **HTML helpers:** text is escaped, `javascript:` links are blocked, CSS colors are
  validated, heading levels are clamped.
- **Resource guards:** while/repeat/range/power/string-repeat limits stop runaway programs.
- **SQL:** pass values as parameters, e.g. `db_exec("... WHERE name = ?", [name])`.

## Honest scope
A `.zt` program is code, like Python or JavaScript. The sandbox limits accidents and
common attacks from data (paths, URLs, form input), but only run programs you trust.
Report issues to Crowworx via the GitHub repository.
