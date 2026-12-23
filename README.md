# Smart Library System

A library management app for CSCI 310. Librarians can search the catalog, register members, borrow and return books, track due dates and late fines, see each member's loan history, and run commands in a built-in mini-language console.

## Versions
- **Python (Flask)**: `app.py` and `library.py`
- **Static web page**: `index.html` (open it in a browser, or host with GitHub Pages)

Live demo: ADD LINK HERE

## Run the Python version
```
pip install -r requirements.txt
python app.py
```
Then open http://127.0.0.1:5000. Data is saved in `data.json` (created on first run).

## Run the tests
```
pip install pytest
python -m pytest tests
```

## Mini-interpreter commands
`HELP`, `LIST [category]`, `SEARCH "text"`, `COUNT books|available|loans|overdue`, `STATUS bookId`, `BORROW memberId bookId`, `RETURN memberId bookId`, `FINE memberId`, `RECOMMEND memberId`. Numeric results can be added, e.g. `FINE M1 + FINE M2`.

## Paradigms
- Object-oriented: `Book`, `Member`, `Loan`, `Library`
- Functional: `fine()`, `search()`, `recommend()`
- Logic-style: the `RULES` list of borrowing conditions
- Imperative: interpreter loop and web handlers

## Team
ADD NAMES, STUDENT IDS AND CONTRIBUTIONS HERE

## Still to add
`screenshots/`, `prompts.md`, `testing.md`
