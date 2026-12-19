"""Smart Library System - core logic and mini-interpreter.

Paradigms used:
  * Object-oriented : Book, Member, Loan dataclasses and the Library service class
  * Functional      : pure comprehensions / sum() pipelines (fine, search, recommend)
  * Logic-style     : borrowing RULES are declarative (message, predicate) facts
  * Imperative      : the interpreter loop and the CLI
"""
import json
import os
import shlex
from dataclasses import dataclass, asdict
from datetime import date, timedelta
from typing import Optional

LOAN_DAYS, LIMIT, RATE = 14, 3, 1          # 14-day loan, 3 books, 1 AED per late day
CATEGORIES = ["Computing", "Science", "Fiction", "History", "Business"]
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")


class LibraryError(Exception):
    """Raised for any rule or input problem; the message is shown to the user."""


# ---------------------------------------------------------------- OOP: entities
@dataclass
class Book:
    id: str
    title: str
    author: str
    category: str
    copies: int


@dataclass
class Member:
    id: str
    name: str
    email: str


@dataclass
class Loan:
    member: str
    book: str
    out: str
    due: str
    returned: Optional[str] = None


# ------------------------------------------------- Logic style: rules as facts
# Each rule is (message, predicate). A borrow is allowed only if every predicate holds.
RULES = [
    ("Member not found", lambda L, m, b: m is not None),
    ("Book not found", lambda L, m, b: b is not None),
    ("No copies available right now", lambda L, m, b: L.free(b) > 0),
    (f"Borrowing limit of {LIMIT} books reached",
     lambda L, m, b: len(L.active(lambda l: l.member == m.id)) < LIMIT),
    ("Member has unpaid overdue fines", lambda L, m, b: L.fine(m.id) == 0),
    ("Member already has this title",
     lambda L, m, b: not L.active(lambda l: l.member == m.id and l.book == b.id)),
]


class Library:
    def __init__(self, books, members, loans):
        self.books, self.members, self.loans = books, members, loans

    # ---- storage
    @classmethod
    def seed(cls):
        t = date.today()
        d = lambda n: (t + timedelta(days=n)).isoformat()
        rows = [("Introduction to Algorithms", "Cormen et al.", "Computing", 2),
                ("Structure and Interpretation of Computer Programs", "Abelson, Sussman", "Computing", 1),
                ("Clean Code", "Robert C. Martin", "Computing", 3),
                ("Programming Language Pragmatics", "Michael Scott", "Computing", 2),
                ("A Brief History of Time", "Stephen Hawking", "Science", 2),
                ("The Selfish Gene", "Richard Dawkins", "Science", 1),
                ("Cosmos", "Carl Sagan", "Science", 2),
                ("The Alchemist", "Paulo Coelho", "Fiction", 3),
                ("Dune", "Frank Herbert", "Fiction", 1),
                ("Sapiens", "Yuval Noah Harari", "History", 2),
                ("The Silk Roads", "Peter Frankopan", "History", 1),
                ("The Lean Startup", "Eric Ries", "Business", 2)]
        books = [Book(f"B{i}", *r) for i, r in enumerate(rows, 1)]
        members = [Member("M1", "Aisha Rahman", "aisha@example.com"),
                   Member("M2", "Omar Khalid", "omar@example.com"),
                   Member("M3", "Priya Nair", "priya@example.com")]
        loans = [Loan("M1", "B1", d(-24), d(-10)),               # overdue
                 Loan("M2", "B8", d(-9), d(5)),
                 Loan("M3", "B3", d(-40), d(-26), d(-27))]       # history
        return cls(books, members, loans)

    @classmethod
    def load(cls, path=DATA_FILE):
        try:
            with open(path, encoding="utf-8") as f:
                raw = json.load(f)
            return cls([Book(**b) for b in raw["books"]],
                       [Member(**m) for m in raw["members"]],
                       [Loan(**l) for l in raw["loans"]])
        except (OSError, ValueError, KeyError, TypeError):
            lib = cls.seed()
            lib.save(path)
            return lib

    def save(self, path=DATA_FILE):
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"books": [asdict(b) for b in self.books],
                       "members": [asdict(m) for m in self.members],
                       "loans": [asdict(l) for l in self.loans]}, f, indent=2)

    # ---- lookups
    def book(self, i):
        return next((b for b in self.books if b.id == str(i).upper()), None)

    def member(self, i):
        return next((m for m in self.members if m.id == str(i).upper()), None)

    def active(self, pred=lambda l: True):
        return [l for l in self.loans if l.returned is None and pred(l)]

    def free(self, b):
        return b.copies - len(self.active(lambda l: l.book == b.id))

    # ---- functional: pure calculations
    def fine(self, mid, as_of=None):
        as_of = as_of or date.today()
        return sum(max(0, (as_of - date.fromisoformat(l.due)).days) * RATE
                   for l in self.active(lambda l: l.member == str(mid).upper()))

    def search(self, q="", cat="", only_free=False):
        q = q.strip().lower()
        return [b for b in self.books
                if (not q or q in f"{b.title} {b.author}".lower())
                and (not cat or b.category == cat)
                and (not only_free or self.free(b) > 0)]

    def recommend(self, mid):
        m = self.member(mid)
        if not m:
            raise LibraryError("Member not found")
        seen = [self.book(l.book) for l in self.loans if l.member == m.id]
        score = lambda c: sum(1 for b in seen if b.category == c)
        pool = [b for b in self.books if self.free(b) > 0 and b not in seen]
        return sorted(pool, key=lambda b: (-score(b.category), b.title))[:3]

    # ---- actions
    def problem(self, mid, bid):
        m, b = self.member(mid), self.book(bid)
        return next((msg for msg, ok in RULES if not ok(self, m, b)), None)

    def borrow(self, mid, bid):
        if (p := self.problem(mid, bid)):
            raise LibraryError(p)
        loan = Loan(str(mid).upper(), str(bid).upper(), date.today().isoformat(),
                    (date.today() + timedelta(days=LOAN_DAYS)).isoformat())
        self.loans.append(loan)
        return loan

    def give_back(self, mid, bid, as_of=None):
        as_of = as_of or date.today()
        loan = next(iter(self.active(lambda l: l.member == str(mid).upper()
                                     and l.book == str(bid).upper())), None)
        if not loan:
            raise LibraryError("No active loan for that member and book")
        loan.returned = as_of.isoformat()
        return max(0, (as_of - date.fromisoformat(loan.due)).days) * RATE

    def _next_id(self, prefix, items):
        return f"{prefix}{max([int(i.id[1:]) for i in items], default=0) + 1}"

    def add_book(self, title, author, category, copies):
        title, author = title.strip(), author.strip()
        if not title or not author:
            raise LibraryError("Enter both a title and an author.")
        if category not in CATEGORIES:
            raise LibraryError("Choose a valid category.")
        try:
            copies = int(copies)
        except (TypeError, ValueError):
            copies = 0
        if copies < 1:
            raise LibraryError("Copies must be a whole number of 1 or more.")
        if any(b.title.lower() == title.lower() for b in self.books):
            raise LibraryError("That title is already in the catalog.")
        b = Book(self._next_id("B", self.books), title, author, category, copies)
        self.books.append(b)
        return b

    def add_member(self, name, email):
        name, email = name.strip(), email.strip()
        if len(name) < 2:
            raise LibraryError("Enter the member's full name.")
        if "@" not in email or "." not in email.split("@")[-1] or " " in email:
            raise LibraryError("Enter a valid email such as name@example.com.")
        if any(m.email.lower() == email.lower() for m in self.members):
            raise LibraryError("A member with that email already exists.")
        m = Member(self._next_id("M", self.members), name, email)
        self.members.append(m)
        return m


# ------------------------------------------------------------ Mini-interpreter
# Pipeline: tokenize (shlex keeps "quoted phrases") -> look up command -> check
# argument count -> evaluate -> format result.  "A + B" adds numeric results.
def _line(L, b):
    return f"{b.id}  {b.title} ({b.category}) - {L.free(b)}/{b.copies} free"


def _list(L, cat=None):
    cat = cat.capitalize() if cat else ""
    if cat and cat not in CATEGORIES:
        raise LibraryError(f'Unknown category "{cat}"')
    return "\n".join(_line(L, b) for b in L.search("", cat))


def _search(L, q):
    r = L.search(q)
    if not r:
        raise LibraryError(f'No books match "{q}"')
    return "\n".join(_line(L, b) for b in r)


def _count(L, what):
    f = {"books": lambda: len(L.books),
         "available": lambda: sum(L.free(b) for b in L.books),
         "loans": lambda: len(L.active()),
         "overdue": lambda: len(L.active(lambda l: l.due < date.today().isoformat()))}.get(what.lower())
    if not f:
        raise LibraryError(f'COUNT does not know "{what}"')
    return f()


def _status(L, bid):
    b = L.book(bid)
    if not b:
        raise LibraryError(f'Book "{bid}" not found')
    on = [f"  on loan to {l.member}, due {l.due}" for l in L.active(lambda l: l.book == b.id)]
    return "\n".join([_line(L, b)] + on)


def _borrow(L, m, b):
    l = L.borrow(m, b)
    L.save()
    return f"{l.member} borrowed {l.book}. Due {l.due}"


def _return(L, m, b):
    fine = L.give_back(m, b)
    L.save()
    return f"Returned. Fine: {fine} AED"


def _fine(L, m):
    if not L.member(m):
        raise LibraryError(f'Member "{m}" not found')
    return L.fine(m)


def _recommend(L, m):
    r = L.recommend(m)
    return "\n".join(_line(L, b) for b in r) if r else "Nothing to recommend yet"


# name -> (min args, max args, usage, function)
COMMANDS = {
    "HELP": (0, 0, "HELP", lambda L: "Commands:\n" + "\n".join(
        "  " + c[2] for c in COMMANDS.values()) + "\nAdd numbers with +, e.g. FINE M1 + FINE M2"),
    "LIST": (0, 1, "LIST [category]", _list),
    "SEARCH": (1, 1, 'SEARCH "text"', _search),
    "COUNT": (1, 1, "COUNT books|available|loans|overdue", _count),
    "STATUS": (1, 1, "STATUS bookId", _status),
    "BORROW": (2, 2, "BORROW memberId bookId", _borrow),
    "RETURN": (2, 2, "RETURN memberId bookId", _return),
    "FINE": (1, 1, "FINE memberId", _fine),
    "RECOMMEND": (1, 1, "RECOMMEND memberId", _recommend),
}


def _eval_one(L, text):
    try:
        tokens = shlex.split(text)
    except ValueError:
        raise LibraryError("Unbalanced quotation marks")
    if not tokens:
        raise LibraryError("Empty expression")
    cmd = COMMANDS.get(tokens[0].upper())
    if not cmd:
        raise LibraryError(f'Unknown command "{tokens[0]}". Type HELP')
    lo, hi, usage, fn = cmd
    args = tokens[1:]
    if not lo <= len(args) <= hi:
        raise LibraryError(f"Wrong number of arguments. Usage: {usage}")
    return fn(L, *args)


def interpret(L, source):
    """Evaluate one expression and return the text to display."""
    parts = source.split(" + ")
    if len(parts) == 1:
        return str(_eval_one(L, source))
    values = [_eval_one(L, p) for p in parts]
    if not all(isinstance(v, int) for v in values):
        raise LibraryError("Only numeric results can be added with +")
    return str(sum(values))


if __name__ == "__main__":                       # command-line console
    lib = Library.load()
    print("Smart Library console. Type HELP, or QUIT to leave.")
    while (line := input("> ").strip()).upper() not in ("QUIT", "EXIT"):
        try:
            print(interpret(lib, line))
        except LibraryError as e:
            print("Error:", e)
