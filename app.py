"""Smart Library System - Flask web app.  Run:  python app.py"""
from datetime import date
from flask import Flask, flash, redirect, render_template, request, url_for
from jinja2 import DictLoader
from library import (CATEGORIES, LIMIT, LOAN_DAYS, RATE, Library, LibraryError, interpret)

app = Flask(__name__)
app.secret_key = "change-me-in-production"
lib = Library.load()
console_log = ["Smart Library console. Type HELP."]

BASE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Smart Library</title>
<style>
:root{--bg:#eef2f1;--panel:#fff;--ink:#10252e;--mut:#5b6f76;--line:#d3dcda;--acc:#2f5d8a;--bad:#b3261e;--ok:#1f7a4d}
@media(prefers-color-scheme:dark){:root{--bg:#0e1a1f;--panel:#16272e;--ink:#e6eef0;--mut:#93a8af;--line:#2a3f47;--acc:#7fb0e0;--bad:#ff8a80;--ok:#6fd0a0}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}
header{display:flex;flex-wrap:wrap;gap:8px 24px;align-items:center;padding:14px 20px;background:var(--panel);border-bottom:1px solid var(--line)}
h1{font:700 22px Georgia,serif;margin:0}h2{font:700 19px Georgia,serif;margin:0 0 10px}
nav a{padding:8px 12px;border-radius:6px;color:var(--mut);text-decoration:none;font-weight:600}nav a.on{background:var(--acc);color:var(--bg)}
main{max-width:1000px;margin:0 auto;padding:20px}.card{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:16px;margin-bottom:16px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:16px}
.stat{background:var(--panel);border:1px solid var(--line);border-left:5px solid var(--acc);border-radius:6px;padding:12px}.stat b{display:block;font:700 26px Georgia,serif}.stat span{color:var(--mut);font-size:14px}
form.row{display:flex;gap:10px;flex-wrap:wrap;align-items:end;margin-bottom:8px}label{display:flex;flex-direction:column;font-size:14px;color:var(--mut);gap:4px;flex:1;min-width:150px}
input,select,button{font:inherit;padding:9px 10px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink)}button{background:var(--acc);color:var(--bg);border:0;font-weight:600;cursor:pointer}
.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:15px}th,td{text-align:left;padding:8px;border-bottom:1px solid var(--line)}th{color:var(--mut);font-size:14px}
.msg{padding:10px 12px;border-radius:6px;margin-bottom:12px;border:1px solid}.err{color:var(--bad);border-color:var(--bad)}.ok{color:var(--ok);border-color:var(--ok)}
pre{background:#0b161a;color:#d9ecef;padding:12px;border-radius:8px;height:300px;overflow:auto;white-space:pre-wrap;font-size:14px}.mut{color:var(--mut)}
</style></head><body>
<header><h1>Smart Library</h1><nav>
{% for ep,label in [('dashboard','Dashboard'),('catalog','Catalog'),('desk','Borrow &amp; return'),('members','Members'),('console','Console')] %}
<a href="{{ url_for(ep) }}" class="{{ 'on' if request.endpoint==ep }}">{{ label|safe }}</a>{% endfor %}</nav></header>
<main>{% for cat,m in get_flashed_messages(with_categories=true) %}<div class="msg {{cat}}" role="alert">{{ m }}</div>{% endfor %}
{% block body %}{% endblock %}</main></body></html>"""

PAGES = {
"dashboard.html": """{% extends 'base.html' %}{% block body %}<h2>Today at the library</h2><div class="stats">
<div class="stat"><b>{{ titles }}</b><span>Titles</span></div><div class="stat"><b>{{ shelf }}</b><span>Copies on the shelf</span></div>
<div class="stat"><b>{{ on_loan }}</b><span>Books on loan</span></div><div class="stat"><b>{{ fines }} AED</b><span>Fines owed</span></div></div>
<div class="card"><h2>Overdue books</h2>{% if overdue %}<div class="scroll"><table><tr><th>Book</th><th>Member</th><th>Due</th><th>Fine</th></tr>
{% for l,b,m,f in overdue %}<tr><td>{{ b.title }}</td><td>{{ m.name }}</td><td>{{ l.due }}</td><td>{{ f }} AED</td></tr>{% endfor %}</table></div>
{% else %}<p class="mut">Nothing is overdue.</p>{% endif %}</div>
<div class="card"><h2>Loan rules</h2><p class="mut">Loans last {{ days }} days. Members can hold up to {{ limit }} books. Late returns cost {{ rate }} AED per day, and members with unpaid fines cannot borrow.</p></div>{% endblock %}""",
"catalog.html": """{% extends 'base.html' %}{% block body %}<div class="card"><h2>Find a book</h2>
<form class="row" method="get"><label>Title or author<input name="q" value="{{ q }}"></label>
<label>Category<select name="cat"><option value="">All</option>{% for c in cats %}<option {{ 'selected' if c==cat }}>{{ c }}</option>{% endfor %}</select></label>
<label>Availability<select name="avail"><option value="">Any</option><option value="1" {{ 'selected' if avail }}>Available now</option></select></label><button>Search</button></form>
{% if books %}<div class="scroll"><table><tr><th>ID</th><th>Title</th><th>Author</th><th>Category</th><th>Free</th></tr>
{% for b in books %}<tr><td>{{ b.id }}</td><td>{{ b.title }}</td><td>{{ b.author }}</td><td>{{ b.category }}</td><td>{{ free[b.id] }} of {{ b.copies }}</td></tr>{% endfor %}</table></div>
{% else %}<p class="mut">No books match. Try a shorter search or clear the filters.</p>{% endif %}</div>
<div class="card"><h2>Add a book</h2><form class="row" method="post"><label>Title<input name="title"></label><label>Author<input name="author"></label>
<label>Category<select name="category">{% for c in cats %}<option>{{ c }}</option>{% endfor %}</select></label><label>Copies<input name="copies" type="number" value="1"></label><button>Add book</button></form></div>{% endblock %}""",
"desk.html": """{% extends 'base.html' %}{% block body %}<div class="card"><h2>Borrow a book</h2><form class="row" method="post"><input type="hidden" name="action" value="borrow">
<label>Member<select name="member">{% for m in members %}<option value="{{ m.id }}">{{ m.name }} ({{ m.id }})</option>{% endfor %}</select></label>
<label>Book<select name="book">{% for b in books %}<option value="{{ b.id }}">{{ b.title }} - {{ free[b.id] }} free</option>{% endfor %}</select></label><button>Borrow</button></form></div>
<div class="card"><h2>Return a book</h2><form class="row" method="post"><input type="hidden" name="action" value="return">
<label>Active loan<select name="loan">{% for l in loans %}<option value="{{ l.member }}|{{ l.book }}">{{ names[l.member] }}: {{ titles[l.book] }}</option>{% else %}<option value="">No active loans</option>{% endfor %}</select></label>
<label>Return date<input type="date" name="date" value="{{ today }}"></label><button>Return</button></form></div>{% endblock %}""",
"members.html": """{% extends 'base.html' %}{% block body %}<div class="card"><h2>Members</h2><div class="scroll"><table><tr><th>ID</th><th>Name</th><th>Email</th><th>On loan</th><th>Fine</th><th>Suggested next read</th></tr>
{% for m,n,f,r in rows %}<tr><td>{{ m.id }}</td><td>{{ m.name }}</td><td>{{ m.email }}</td><td>{{ n }} of {{ limit }}</td><td>{{ f }} AED</td><td>{{ r.title if r else '-' }}</td></tr>{% endfor %}</table></div></div>
<div class="card"><h2>Loan history</h2>{% if history %}<div class="scroll"><table><tr><th>Member</th><th>Book</th><th>Borrowed</th><th>Due</th><th>Returned</th><th>Status</th></tr>
{% for l,m,b,status in history %}<tr><td>{{ m.name }} ({{ m.id }})</td><td>{{ b.title }}</td><td>{{ l.out }}</td><td>{{ l.due }}</td><td>{{ l.returned or 'Not yet returned' }}</td><td>{{ status }}</td></tr>{% endfor %}</table></div>
{% else %}<p class="mut">No loans yet.</p>{% endif %}</div>
<div class="card"><h2>Register a member</h2><form class="row" method="post"><label>Full name<input name="name"></label><label>Email<input name="email" type="email"></label><button>Register</button></form></div>{% endblock %}""",
"console.html": """{% extends 'base.html' %}{% block body %}<div class="card"><h2>Command console</h2><p class="mut">Type HELP to see every command. Example: <code>FINE M1 + FINE M2</code></p>
<pre>{{ log|join('\\n') }}</pre><form class="row" method="post"><label>Expression<input name="cmd" autocomplete="off" autofocus></label><button>Run</button></form></div>{% endblock %}"""}
app.jinja_loader = DictLoader({"base.html": BASE, **PAGES})


def attempt(fn):
    """Run a library action, save on success, flash the result either way."""
    try:
        flash(fn(), "ok")
        lib.save()
    except LibraryError as e:
        flash(str(e), "err")


@app.route("/")
def dashboard():
    today = date.today().isoformat()
    overdue = [(l, lib.book(l.book), lib.member(l.member), lib.fine(l.member))
               for l in lib.active(lambda l: l.due < today)]
    return render_template("dashboard.html", titles=len(lib.books), shelf=sum(lib.free(b) for b in lib.books),
                           on_loan=len(lib.active()), fines=sum(lib.fine(m.id) for m in lib.members),
                           overdue=overdue, days=LOAN_DAYS, limit=LIMIT, rate=RATE)


@app.route("/catalog", methods=["GET", "POST"])
def catalog():
    if request.method == "POST":
        f = request.form
        attempt(lambda: f'Added "{lib.add_book(f["title"], f["author"], f["category"], f["copies"]).title}".')
        return redirect(url_for("catalog"))
    q, cat, avail = request.args.get("q", ""), request.args.get("cat", ""), request.args.get("avail", "")
    return render_template("catalog.html", books=lib.search(q, cat, bool(avail)), q=q, cat=cat, avail=avail,
                           cats=CATEGORIES, free={b.id: lib.free(b) for b in lib.books})


@app.route("/desk", methods=["GET", "POST"])
def desk():
    if request.method == "POST":
        f = request.form
        if f["action"] == "borrow":
            attempt(lambda: f"Borrowed. Due back {lib.borrow(f['member'], f['book']).due}.")
        else:
            def give_back():
                if not f.get("loan"):
                    raise LibraryError("There are no active loans to return.")
                try:
                    when = date.fromisoformat(f.get("date", ""))
                except ValueError:
                    raise LibraryError("Choose a valid return date.")
                m, b = f["loan"].split("|")
                fine = lib.give_back(m, b, when)
                return f"Returned late. Fine: {fine} AED." if fine else "Returned on time. No fine."
            attempt(give_back)
        return redirect(url_for("desk"))
    return render_template("desk.html", members=lib.members, books=lib.books, loans=lib.active(),
                           free={b.id: lib.free(b) for b in lib.books}, today=date.today().isoformat(),
                           names={m.id: m.name for m in lib.members}, titles={b.id: b.title for b in lib.books})


@app.route("/members", methods=["GET", "POST"])
def members():
    if request.method == "POST":
        attempt(lambda: f"Registered {lib.add_member(request.form['name'], request.form['email']).name}.")
        return redirect(url_for("members"))
    rows = [(m, len(lib.active(lambda l: l.member == m.id)), lib.fine(m.id), (lib.recommend(m.id) or [None])[0])
            for m in lib.members]
    today = date.today().isoformat()

    def status(l):
        if l.returned:
            return "Returned late" if l.returned > l.due else "Returned on time"
        return "Overdue" if l.due < today else "On loan"

    history = [(l, lib.member(l.member), lib.book(l.book), status(l))
               for l in sorted(lib.loans, key=lambda l: (l.member, l.out), reverse=False)]
    return render_template("members.html", rows=rows, limit=LIMIT, history=history)


@app.route("/console", methods=["GET", "POST"])
def console():
    if request.method == "POST":
        cmd = request.form.get("cmd", "").strip()
        console_log.append("> " + cmd)
        try:
            console_log.append(interpret(lib, cmd))
        except LibraryError as e:
            console_log.append("Error: " + str(e))
        return redirect(url_for("console"))
    return render_template("console.html", log=console_log[-40:])


if __name__ == "__main__":
    app.run(debug=True)
