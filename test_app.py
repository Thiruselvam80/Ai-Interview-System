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


@pytest.mark.parametrize("mode", ["HR", "Technical"])
def test_distinct_questions(mode):
    c = account()
    r = new(c, mode=mode, job="Docker, Python", count=12, level=2)
    first = r["question"]
    assert first["level"] == 2 and first["lead"]
    seen = set()
    for _ in range(12):
        q = r["question"]
        assert q["topic"] in server.bank.MODES[mode] and q["prompt"] not in seen
        seen.add(q["prompt"])
        r = submit(c, r, "I need to think about that.").raise_for_status().json()
    assert not r["question"]
    if mode == "HR":
        assert new(c, mode=mode, level=2)["question"]["topic"] != first["topic"]
        assert (
            c.post(
                "/api/interview/create",
                json=dict(mode=mode, topics=["Python"], role="Engineer", count=1),
            ).status_code
            == 400
        )
    else:
        assert first["topic"] in {"Networking", "Python", "Docker"}


def test_resume_plan_without_timer():
    c = account()
    raw = b"Sample Candidate\nTarget role: DevOps engineer\n3 years of experience\nSkills: Python, Docker and Linux\nProjects: Weather Service"
    profile = (
        c.post("/api/resume/upload", files={"file": ("cv.txt", raw)})
        .raise_for_status()
        .json()
    )
    s = profile["suggestion"]
    assert s["role"] == "DevOps engineer" and s["role_source"] == "resume"
    assert s["level"] == 1 and s["count"] == 7 and s["minutes"] == 20
    assert s["mode"] == "Resume" and "Docker" in s["topics"]
    assert "Weather Service" in s["brief"]
    assert c.get("/api/me").json()["profile"] == profile
    cfg = {k: s[k] for k in ("role", "level", "count", "minutes", "mode", "topics")}
    cfg["job"] = s["brief"]
    plan = c.post("/api/interview/plan", json=cfg).raise_for_status().json()
    assert "expires" not in plan and "Docker" in plan["matched"]
    assert c.get("/api/candidate/progress").json() == []
    assert "Weather Service" in new(c, **cfg)["question"]["prompt"]
    assert (
        resume("cv.txt", b"A Candidate\nHR recruiter\nExperience: People operations")[
            "suggestion"
        ]["mode"]
        == "HR"
    )


@pytest.mark.parametrize(
    "mode,domain,text",
    [
        ("HR", "hr", "I enjoy helping a team and want to learn and grow in this role."),
        (
            "Technical",
            "technical",
            "Client sends SYN, server replies SYN-ACK, then final ACK.",
        ),
    ],
)
def test_live_classifier(monkeypatch, mode, domain, text):
    import evaluate as scoring

    c = account()
    r = new(c, mode=mode)
    data = dict(id=r["id"], revision=0, text=text)
    result = c.post("/api/evaluate/answer", json=data).raise_for_status().json()
    meta = result["model"]
    assert meta["domain"] == domain and meta["points"] > 0
    assert meta["baseline"] + meta["points"] == pytest.approx(result["score"])
    assert result["model_probability"] > 0.5
    with monkeypatch.context() as m:
        m.setitem(scoring.weights()[domain], "coefficients", [-30] + [0] * 5)
        zero = c.post("/api/evaluate/answer", json=data).raise_for_status().json()
        assert zero["score"] == meta["baseline"] < result["score"]
    assert submit(c, r, text).status_code == 200
    saved = c.get("/api/interview/" + r["id"] + "/report").json()["history"][0]
    assert saved["model"] == meta and saved["score"] == result["score"]


@pytest.mark.parametrize("lang", list(server.learning.TRACKS))
def test_course_stages(lang):
    c = account()
    path = "/api/courses/" + lang
    rows = c.get("/api/courses").json()[lang]
    assert len(rows) == 4 and not any(row["unlocked"] for row in rows[1:])
    assert all(set(row) == {"title", "stage", "unlocked"} for row in rows)
    assert c.get(path + "/review").status_code == 409
    assert c.post(path + "/1", json={"action": "open"}).status_code == 409
    for i, item in enumerate(server.learning.TRACKS[lang]):

        def act(action, **fields):
            return c.post(path + "/" + str(i), json=dict(action=action, **fields))

        reading = act("open").raise_for_status().json()
        assert reading["example"] and reading["body"] and reading["walkthrough"]
        assert "quiz" not in reading and "task" not in reading
        assert act("quiz", choices=[0, 0]).status_code == 409
        quiz = act("read").json()
        assert len(quiz["quiz"]) == 2 and "task" not in quiz
        assert all("answer" not in q for q in quiz["quiz"])
        assert act("code", code=item.solution).status_code == 409
        choices = [
            q["options"].index(k["answer"]) for q, k in zip(quiz["quiz"], item.quiz)
        ]
        assert act("quiz", choices=[(v + 1) % 3 for v in choices]).json()["stage"] == 1
        lab = act("quiz", choices=choices).json()
        assert lab["stage"] == 2 and lab["task"] and "solution" not in lab
        assert act("code", code="99999").json()["stage"] == 2
        assert act("code", code="unknown.method()").status_code == 422
        finished = act("code", code=item.solution).raise_for_status().json()
        assert finished["stage"] == 3 and all(
            row["passed"] for row in finished["cases"]
        )
        assert act("read").json()["stage"] == 3
        assert c.get("/api/courses").json()[lang][i]["stage"] == 3
    assert c.get(path + "/review").json() == server.courses[lang]
    assert account().get(path + "/review").status_code == 409


@pytest.mark.parametrize(
    "lang,idx,invalid",
    [
        ("python", 0, "__import__(os)"),
        ("java", 1, "a.lower()"),
        ("javascript", 1, "a == b"),
        ("c", 2, "a[-1]"),
        ("python", 3, "score >= 50 && score <= 100"),
    ],
)
def test_simulator_checks_language(lang, idx, invalid):
    with pytest.raises(ValueError):
        server.learning.check_code(lang, server.learning.TRACKS[lang][idx], invalid)


def test_pending_legacy_hr_question():
    c = account()
    r = new(c, mode="HR")
    with server.engine.begin() as db:
        t = server.runs
        row = t.c.id == r["id"]
        s = db.scalar(server.select(t.c.state).where(row))
        s["cfg"]["pool"] = ["Project", "Behavioral"]
        s["question"] = dict(
            id=27, topic="Project", level=0, prompt="Old project question"
        )
        db.execute(server.update(t).where(row).values(state=s))
    pending = c.get("/api/candidate/progress").json()[0]
    assert pending["expires"] == r["expires"]
    assert pending["question"]["topic"] in server.bank.SOFT
    assert (
        submit(c, pending, "I want to learn from the team in this role.").status_code
        == 200
    )
    result = c.get("/api/interview/" + r["id"] + "/report").json()
    assert result["history"][0]["prompt"] == pending["question"]["prompt"]
    assert result["history"][0]["model"]["domain"] == "hr"
