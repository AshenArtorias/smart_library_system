import pytest
from library import Library, LibraryError, interpret


@pytest.fixture
def lib(tmp_path, monkeypatch):
    monkeypatch.setattr("library.DATA_FILE", str(tmp_path / "d.json"))
    L = Library.seed()
    L.save = lambda *a, **k: None
    return L


def test_overdue_fine(lib):
    assert lib.fine("M1") == 10


def test_blocked_by_fines(lib):
    with pytest.raises(LibraryError, match="unpaid"):
        lib.borrow("M1", "B5")


def test_borrow_and_limit(lib):
    for b in ("B5", "B7", "B8"):
        lib.borrow("M3", b)
    with pytest.raises(LibraryError, match="limit"):
        lib.borrow("M3", "B10")


def test_no_copies(lib):
    lib.borrow("M3", "B2")
    with pytest.raises(LibraryError, match="No copies"):
        lib.borrow("M2", "B2")


def test_interpreter(lib):
    assert interpret(lib, "FINE M1 + FINE M2") == "10"
    assert 'Clean Code' in interpret(lib, 'SEARCH "clean"')
    for bad in ("", "DANCE", "FINE", 'SEARCH "x', "LIST + FINE M1"):
        with pytest.raises(LibraryError):
            interpret(lib, bad)
