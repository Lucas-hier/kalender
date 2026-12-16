#!/usr/bin/env python3
"""Kalender-Server, nur Standardbibliothek. kalender.html muss daneben liegen.

  python3 kalender-server.py add NAME        Benutzer anlegen / Passwort ändern
  python3 kalender-server.py del NAME        Benutzer samt Daten löschen
  python3 kalender-server.py [HOST] [PORT]   starten (Standard: 127.0.0.1 1414)
"""
import getpass, hashlib, hmac, json, os, re, secrets, sqlite3, sys
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DIR = Path(__file__).resolve().parent
DB = DIR / "kalender.db"


def sql(query, *args):
    with closing(sqlite3.connect(DB)) as con, con:
        return con.execute(query, args).fetchall()


def hash_pw(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 200_000)


def add(name, pw):
    salt = os.urandom(16)
    # The very first user becomes admin, otherwise nobody could open /admin.
    sql("INSERT INTO users (name, salt, hash, data, admin) VALUES (?, ?, ?, '{}', NOT EXISTS (SELECT 1 FROM users)) ON CONFLICT(name) DO UPDATE "
        "SET salt = excluded.salt, hash = excluded.hash", name, salt, hash_pw(pw, salt))


def init():
    sql("CREATE TABLE IF NOT EXISTS users (name TEXT PRIMARY KEY, salt BLOB, hash BLOB, data TEXT)")
    cols = [c[1] for c in sql("PRAGMA table_info(users)")]
    if "color" not in cols:
        sql("ALTER TABLE users ADD color TEXT NOT NULL DEFAULT '#c04aff'")
    if "admin" not in cols:
        sql("ALTER TABLE users ADD admin INTEGER NOT NULL DEFAULT 0")


# token -> (name, salt). A new password means a new salt, which ends old sessions.
# shortcut: sessions live in memory, a restart logs everyone out.
sessions = {}

STYLE = """<!DOCTYPE html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>
:root{color-scheme:dark}
html{background:#161616}
body{font:15px system-ui;color:#eee;max-width:MAXpx;margin:15vh auto;padding:0 12px}
.box{display:grid;gap:10px;padding:20px;margin:12px 0;background:#1e1e1e;border:1px solid #303030;border-radius:8px}
h1,h3{margin:0;font-weight:600}a{color:#5b8def}
input,button{font:inherit;color:inherit;background:#ffffff0a;border:1px solid #383838;border-radius:8px;padding:9px}
button{cursor:pointer;transition:.2s}button:hover{border-color:#5b8def}
input[type=color]{padding:3px;height:40px;width:100%;box-sizing:border-box}
#fehler{color:#ff6b81}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>"""

LOGIN = STYLE.replace("MAX", "340") + """<title>Login</title>
<form class="box" id="f"><h1>Kalender Login</h1>
<input id="n" placeholder="Benutzer" aria-label="Benutzer" autocomplete="username" required autofocus>
<input id="p" type="password" placeholder="Passwort" aria-label="Passwort" autocomplete="current-password" required>
<button>Einloggen</button><div id="fehler" role="alert"></div></form>
<script>
f.onsubmit = async e => {
  e.preventDefault();
  const r = await fetch('/login', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({name: n.value, pw: p.value})});
  if (r.ok) location = '/'; else fehler.textContent = 'Benutzer oder Passwort falsch';
};
</script>"""

ADMIN = STYLE.replace("MAX", "460") + """<title>Admin</title>
<style>body{margin-top:30px}</style>
<h1>Admin</h1><p><a href="/">Zurück zum Kalender</a></p><div id="liste"></div>
<script>
const el = (tag, props) => Object.assign(document.createElement(tag), props);
async function api(body) {
  const r = await fetch('/admin/api', body ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)} : {});
  if (!r.ok) { alert(await r.text() || 'Fehler ' + r.status); return false; }
  return body ? true : r.json();
}
function box(u) {
  const f = el('form', {className: 'box'});
  const name = el('input', {value: u.name || '', placeholder: 'Name', readOnly: !!u.name, required: true});
  const pw = el('input', {type: 'password', placeholder: u.name ? 'Neues Passwort (leer = bleibt)' : 'Passwort', required: !u.name, autocomplete: 'new-password'});
  const color = el('input', {type: 'color', value: u.color || '#4a8cff'});
  const admin = el('input', {type: 'checkbox', checked: !!u.admin});
  const l = el('label', {}); l.append(admin, ' Admin');
  f.append(el('h3', {textContent: u.name || 'Neuer Benutzer'}), name, pw, color, l, el('button', {textContent: u.name ? 'Speichern' : 'Anlegen'}));
  f.onsubmit = async e => {
    e.preventDefault();
    if (await api({name: name.value, pw: pw.value, color: color.value, admin: admin.checked, neu: !u.name})) load();
  };
  if (u.name) {
    const x = el('button', {type: 'button', textContent: 'Löschen'});
    x.onclick = async () => { if (confirm(u.name + ' und alle Daten löschen?') && await api({name: u.name, del: true})) load(); };
    f.append(x);
  }
  return f;
}
async function load() {
  const users = await api();
  if (users) liste.replaceChildren(...users.map(box), box({}));
}
load();
</script>"""

BAR = """<style>
:root{--c:COLOR}
#userbar{display:flex;gap:8px;justify-content:flex-end;align-items:center;margin-bottom:10px}
#userbar b{font-weight:500;color:var(--mu);margin-right:4px}
#userbar a{color:var(--tx);text-decoration:none;font-size:14px;padding:7px 14px;background:var(--fl);border:1px solid var(--li);border-radius:6px;transition:border-color .15s,background .15s,color .15s}
#userbar a:hover,#userbar a:focus-visible{outline:none;border-color:COLOR;background:var(--ho)}
#userbar a.aus:hover,#userbar a.aus:focus-visible{border-color:#e5484d;color:#ff7b7f}
</style><div id="userbar"><b>NAME</b>ADMIN<a class="aus" href="#" onclick="fetch('/logout',{method:'POST',headers:{'Content-Type':'application/json'}}).then(()=>location='/login');return false">Logout</a></div>
"""


class Handler(BaseHTTPRequestHandler):
    timeout = 15

    def send(self, code, body=b"", ctype="text/plain; charset=utf-8", headers=()):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def token(self):
        for part in self.headers.get("Cookie", "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "session":
                return v
        return None

    def user(self):
        name, salt = sessions.get(self.token(), (None, None))
        rows = sql("SELECT color, admin FROM users WHERE name = ? AND salt = ?", name, salt)
        return (name, *rows[0]) if rows else None

    def body(self):
        # application/json forces a CORS preflight, which blocks cross-site writes.
        if self.headers.get_content_type() != "application/json":
            return None
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 5_000_000:
                return None
            data = json.loads(self.rfile.read(size))
        except (TypeError, ValueError):
            return None
        return data if isinstance(data, dict) else None

    def do_GET(self):
        html = "text/html; charset=utf-8"
        if self.path == "/login":
            return self.send(200, LOGIN, html)
        u = self.user()
        if not u:
            return self.send(302, headers=[("Location", "/login")])
        name, color, admin = u
        if self.path == "/":
            safe = name.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            bar = (BAR.replace("COLOR", color)
                   .replace("ADMIN", '<a href="/admin">Admin</a>' if admin else "").replace("NAME", safe))
            page = (DIR / "kalender.html").read_text(encoding="utf-8").replace('<nav id="nav">', bar + '<nav id="nav">', 1)
            self.send(200, page, html)
        elif self.path == "/api":
            self.send(200, sql("SELECT data FROM users WHERE name = ?", name)[0][0], "application/json")
        elif self.path == "/admin" and admin:
            self.send(200, ADMIN, html)
        elif self.path == "/admin/api" and admin:
            rows = sql("SELECT name, color, admin FROM users ORDER BY name")
            self.send(200, json.dumps([dict(name=n, color=c, admin=a) for n, c, a in rows]), "application/json")
        else:
            self.send(404)

    def do_PUT(self):
        u = self.user()
        if not u:
            return self.send(401)
        data = self.body()
        if self.path != "/api" or data is None:
            return self.send(400)
        # shortcut: last write wins per user, add a version check if two devices edit at once.
        sql("UPDATE users SET data = ? WHERE name = ?", json.dumps(data), u[0])
        self.send(204)

    def do_POST(self):
        if self.path == "/logout":
            if self.headers.get_content_type() != "application/json":
                return self.send(400)
            sessions.pop(self.token(), None)
            return self.send(204)
        data = self.body()
        if data is None:
            return self.send(400)
        name, pw = str(data.get("name", "")), str(data.get("pw", ""))
        if self.path == "/login":
            rows = sql("SELECT salt, hash FROM users WHERE name = ?", name)
            if not rows or not hmac.compare_digest(hash_pw(pw, rows[0][0]), rows[0][1]):
                return self.send(401)
            t = secrets.token_urlsafe(32)
            sessions[t] = (name, rows[0][0])
            return self.send(204, headers=[("Set-Cookie", f"session={t}; HttpOnly; SameSite=Strict; Path=/")])
        u = self.user()
        if self.path != "/admin/api" or not u or not u[2]:
            return self.send(403)
        exists = sql("SELECT 1 FROM users WHERE name = ?", name)
        if data.get("del"):
            if name == u[0]:
                return self.send(400, "Du kannst dich nicht selbst löschen")
            sql("DELETE FROM users WHERE name = ?", name)
            return self.send(204)
        color, admin = str(data.get("color", "")), bool(data.get("admin"))
        if not name.strip() or not re.fullmatch("#[0-9a-fA-F]{6}", color) or not (exists or pw):
            return self.send(400, "Name, Passwort oder Farbe ungültig")
        if data.get("neu") and exists:
            return self.send(400, "Benutzer gibt es schon")
        if name == u[0] and not admin:
            return self.send(400, "Du kannst dir Admin nicht selbst wegnehmen")
        if pw:
            add(name, pw)
        sql("UPDATE users SET color = ?, admin = ? WHERE name = ?", color, admin, name)
        self.send(204)


if __name__ == "__main__":
    init()
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "add":
        if ":" in a[1]:
            sys.exit("Name darf keinen ':' enthalten")
        pw = getpass.getpass("Passwort: ")
        if not pw or pw != getpass.getpass("Nochmal: "):
            sys.exit("Leer oder stimmt nicht überein")
        add(a[1], pw)
    elif len(a) == 2 and a[0] == "del":
        if input(f"{a[1]} und alle Daten löschen? [j/N] ").lower() == "j":
            sql("DELETE FROM users WHERE name = ?", a[1])
    else:
        host = a[0] if a else "127.0.0.1"
        port = int(a[1]) if len(a) > 1 else 1414
        print(f"http://{host}:{port}")
        ThreadingHTTPServer((host, port), Handler).serve_forever()
