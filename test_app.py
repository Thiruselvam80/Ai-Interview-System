"""Run with python -m pytest. TEST_DATABASE_URL must point at a disposable database."""

import os
import io
import secrets
import tempfile
import zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi.testclient import TestClient

tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "sqlite:///" + str(Path(tmp.name) / "tests.db")
)
import app as server  # noqa: E402
from evaluate import BANK, evaluate, grammar  # noqa: E402
from media import wer, resume  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def close_database():
    yield
    server.engine.dispose()
    tmp.cleanup()


def account(role="candidate"):
    c = TestClient(server.app)
    data = dict(
        name="Sample",
        email=secrets.token_hex(6) + "@example.test",
        password="temporary-password",
        role=role,
    )
    res = c.post("/api/auth/register", json=data)
    assert res.status_code == 201
    c.headers["Authorization"] = "Bearer " + res.json()["token"]
    return c


def new(c, **extra):
    r = c.post(
        "/api/interview/create", json={"role": "Network engineer", "count": 1, **extra}
    )
    assert r.status_code == 200, r.text
    return r.json()


def submit(
    c,
    r,
    text="The client sends SYN, server replies SYN-ACK, then the client sends ACK.",
    **extra,
):
    return c.post(
        "/api/interview/answer",
        json={"id": r["id"], "revision": r["revision"], "text": text, **extra},
    )


def test_access():
    c = TestClient(server.app)
    assert c.get("/health").json()["ok"]
    assert c.get("/api/me").status_code == 401
    assert (
        c.post(
            "/api/auth/login",
            json={"email": "test@example.org", "password": "12345678"},
        ).status_code
        == 401
    )
    c = account()
    assert c.post("/api/auth/logout").status_code == 200
    assert c.get("/api/me").status_code == 401


def test_share_and_revoke():
    c, other, reviewer = account(), account(), account("reviewer")
    r = new(c)
    url = "/api/interview/" + r["id"]
    code = reviewer.get("/api/me").json()["code"]
    assert c.get(url + "/report").status_code == 409
    assert submit(other, r).status_code == 404
    assert submit(c, r).status_code == 200
    assert submit(c, r).status_code == 409
    assert reviewer.get(url + "/report").status_code == 404
    assert other.get(url + "/report").status_code == 404
    assert c.put(url + "/share", json={"code": code}).status_code == 200
    assert reviewer.get(url + "/report").json()["history"][0]["matched"]
    assert reviewer.get("/api/candidate/progress").json()[0]["id"] == r["id"]
    assert reviewer.delete(url).status_code == 403
    assert c.put(url + "/share", json={"code": ""}).status_code == 200
    assert reviewer.get(url + "/report").status_code == 404
    assert c.delete(url).status_code == 200
    assert c.get(url + "/report").status_code == 404


def test_timer(monkeypatch):
    c = account()
    r = new(c)
    monkeypatch.setattr(server, "now", lambda: r["expires"])
    assert submit(c, r).json()["done"] == 0
    assert c.get("/api/interview/" + r["id"] + "/report").json()["expired"]


def test_docx_resume():
    c = account()
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w") as z:
        lines = [
            "Applicant",
            "Projects",
            "Weather station",
            "Experience: internship",
            "Skills: Python and Docker",
        ]
        z.writestr(
            "word/document.xml",
            '<d xmlns:w="urn:w">'
            + "".join("<w:p><w:t>" + t + "</w:t></w:p>" for t in lines)
            + "</d>",
        )
    res = c.post("/api/resume/upload", files={"file": ("cv.docx", f.getvalue())})
    assert set(res.json()["skills"]) == {"Python", "Docker"}
    r = new(c, mode="Resume", job="Python and SQL")
    assert "Weather station" in r["question"]["prompt"]
    assert "Databases" in r["gaps"] and "Python" in r["match"]
    assert c.delete("/api/resume").status_code == 200
    for name in ("bad.docx", "bad.pdf", "x.exe"):
        assert (
            c.post("/api/resume/upload", files={"file": (name, b"invalid")}).status_code
            == 422
        )


def test_pdf():
    pytest.importorskip("pypdf")
    report = pytest.importorskip("reportlab.pdfgen.canvas")
    buf = io.BytesIO()
    canvas = report.Canvas(buf)
    canvas.drawString(72, 750, "Sample Candidate")
    canvas.drawString(72, 730, "Skills: Linux and Python")
    canvas.save()
    assert "Linux" in resume("test.pdf", buf.getvalue())["skills"]


def test_concurrent():
    c = account()
    r = new(c)
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(lambda _: submit(c, r).status_code, range(2))) == [
            200,
            409,
        ]


def test_adaptive_and_rubric():
    c = account()
    r = new(c, count=3, topics=["Networking"], rubric=[0, 0, 100, 0, 0, 0])
    assert r["question"]["level"] == 0
    assert "concepts" not in r["question"]
    r = submit(c, r).json()
    assert r["question"]["level"] == 1
    r = submit(c, r, "unrelated").json()
    assert r["question"]["level"] == 2
    assert submit(c, r, "unrelated").json()["score"] == 33.3
    assert (
        c.post("/api/interview/create", json={"role": "QA", "rubric": [10]}).status_code
        == 400
    )
    assert (
        c.post(
            "/api/interview/create",
            json={"role": "QA", "topics": ["Python"], "count": 4},
        ).status_code
        == 400
    )


def test_speech_does_not_affect_marks():
    c = account()
    speech = dict(
        text="Something else",
        wpm=100,
        confidence=0.9,
        pauses=3,
        pause_seconds=1,
        seconds=10,
        clipped_percent=0,
    )
    r1 = submit(c, new(c), speech=speech).json()
    r2 = submit(c, new(c)).json()
    assert r1["score"] == r2["score"]
    assert wer("one two three", "one three") == 0.333
    assert wer("Hello.", "hello") == 0
    assert grammar("They is late.") and not grammar("They are late.")


def test_semantics():
    def score(a):
        return evaluate(0, a)["score"]

    assert (
        score("SYN, SYN-ACK, ACK") > score("SYN and SYN-ACK") > score("I like coffee")
    )
    assert score("ACK, SYN-ACK, SYN") < 30
    assert score("TCP uses a three-way handshake") > 0
    assert evaluate(3, "I never use prepared statements.")["review"]
    assert (
        evaluate(
            3, "Bind parameters prevent malicious input from changing query logic."
        )["score"]
        > 55
    )


@pytest.mark.parametrize("i", range(len(BANK)))
def test_full_reference(i):
    assert evaluate(i, " then ".join(g[0] for g in BANK[i].concepts))["score"] >= 75


def test_courses():
    assert sum(map(len, server.courses.values())) == 22
    for course in server.courses.values():
        assert all(q["answer"] in q["options"] and q["explanation"] for q in course)


@pytest.mark.skipif(
    not os.getenv("TEST_AUDIO"), reason="Supply TEST_AUDIO with a spoken phrase"
)
def test_audio():
    c = account()
    result = c.post(
        "/api/interview/transcribe",
        files={"audio": ("speech.wav", Path(os.environ["TEST_AUDIO"]).read_bytes())},
    )
    assert result.status_code == 200, result.text
    r = result.json()
    assert r["text"] and r["seconds"] > 0 and r["wpm"] > 0
    if os.getenv("TEST_REFERENCE"):
        assert wer(os.environ["TEST_REFERENCE"], r["text"]) < 0.3
