import hashlib
import json
import os
import secrets
from statistics import mean
from time import time
from typing import Literal

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import FastAPI, Depends, File, HTTPException, UploadFile
from fastapi.security import HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import (
    create_engine,
    Table,
    Column,
    String,
    Integer,
    JSON,
    ForeignKey,
    MetaData,
    select,
    func,
    insert,
    update,
    delete,
)
from sqlalchemy.exc import IntegrityError
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response

import bank
import learning
import media
from evaluate import ROOT, DIM, DEFAULT, PRESETS, evaluate, model_info

app = FastAPI(title="SkillUp · Smart Interview Evaluator", version="2.1")
engine = create_engine(
    os.getenv("DATABASE_URL", "sqlite:///skillup.db"), pool_pre_ping=True
)
meta = MetaData()
users = Table(
    "users",
    meta,
    Column("id", String(32), primary_key=True),
    Column("name", String(80)),
    Column("email", String(254), unique=True),
    Column("password", String(255)),
    Column("role", String(12)),
    Column("profile", JSON),
    Column("code", String(32), unique=True),
)
sessions = Table(
    "sessions",
    meta,
    Column("digest", String(64), primary_key=True),
    Column("owner", ForeignKey("users.id")),
    Column("expires", Integer),
)
runs = Table(
    "interviews",
    meta,
    Column("id", String(32), primary_key=True),
    Column("owner", ForeignKey("users.id"), index=True),
    Column("reviewer", ForeignKey("users.id"), index=True),
    Column("started", Integer),
    Column("revision", Integer),
    Column("state", JSON),
)
lesson_progress = Table(
    "lesson_progress",
    meta,
    Column("owner", ForeignKey("users.id"), primary_key=True),
    Column("track", String(20), primary_key=True),
    Column("lesson", Integer, primary_key=True),
    Column("stage", Integer, nullable=False),
)
meta.create_all(engine)
hasher = PasswordHasher()
bearer = HTTPBearer(auto_error=False)
courses = json.loads((ROOT / "courses.json").read_text(encoding="utf8"))
completed = Counter("skillup_completed", "Completed practice interviews")
answers = Counter("skillup_answers", "Submitted questions")


def now():
    return int(time())


def require(test, msg, status=400):
    if not test:
        raise HTTPException(status, msg)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


@app.middleware("http")
async def headers(request, call_next):
    if int(request.headers.get("content-length", "0") or "0") > 13_000_000:
        return Response(status_code=413)
    r = await call_next(request)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "no-referrer"
    r.headers["Cache-Control"] = "no-store"
    r.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
    )
    return r


@app.get("/health")
def health():
    with engine.connect() as db:
        db.execute(select(1))
    return {"ok": True}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Login(BaseModel):
    email: str = Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=8, max_length=128)


class Account(Login):
    name: str = Field(min_length=1, max_length=80)
    role: Literal["candidate", "reviewer"] = "candidate"


def ticket(db, uid):
    token = secrets.token_urlsafe(32)
    db.execute(delete(sessions).where(sessions.c.expires <= now()))
    db.execute(
        insert(sessions).values(owner=uid, digest=digest(token), expires=now() + 43200)
    )
    return {"token": token}


@app.post("/api/auth/register", status_code=201)
def register(data: Account):
    uid = secrets.token_hex(16)
    try:
        with engine.begin() as db:
            db.execute(
                insert(users).values(
                    id=uid,
                    name=data.name,
                    email=data.email.lower(),
                    role=data.role,
                    password=hasher.hash(data.password),
                    profile={},
                    code=secrets.token_hex(12),
                )
            )
            return ticket(db, uid)
    except IntegrityError:
        raise HTTPException(409, "Account already registered. Sign in instead.")


@app.post("/api/auth/login")
def login(data: Login):
    with engine.begin() as db:
        u = (
            db.execute(select(users).where(users.c.email == data.email.lower()))
            .mappings()
            .first()
        )
        try:
            require(
                u and hasher.verify(u.password, data.password),
                "Check email and password.",
                401,
            )
        except VerificationError:
            raise HTTPException(401, "Check email and password.")
        return ticket(db, u.id)


def current(auth=Depends(bearer)):
    require(auth, "Please sign in.", 401)
    with engine.connect() as db:
        user = (
            db.execute(
                select(users)
                .join(sessions, sessions.c.owner == users.c.id)
                .where(
                    sessions.c.digest == digest(auth.credentials),
                    sessions.c.expires > now(),
                )
            )
            .mappings()
            .first()
        )
    require(user, "Session expired. Please sign in.", 401)
    return user


def candidate(user=Depends(current)):
    require(user.role == "candidate", "Candidate account required.", 403)
    return user


@app.post("/api/auth/logout")
def logout(auth=Depends(bearer), user=Depends(current)):
    with engine.begin() as db:
        db.execute(
            delete(sessions).where(sessions.c.digest == digest(auth.credentials))
        )
    return {"ok": True}


def with_suggestion(profile):
    if not profile or profile.get("suggestion"):
        return profile
    return dict(profile, suggestion=media.suggest(profile))


@app.get("/api/me")
def me(u=Depends(current)):
    return dict(
        name=u.name,
        role=u.role,
        profile=with_suggestion(u.profile),
        model=model_info(),
        code=u.code if u.role == "reviewer" else "",
        modes=bank.MODES,
        dim=DIM,
        default=DEFAULT,
        presets=PRESETS,
        ser=bool(os.getenv("SER_MODEL")),
    )


@app.post("/api/resume/upload")
def upload(file: UploadFile = File(...), u=Depends(candidate)):
    data = file.file.read(4_000_001)
    require(len(data) <= 4_000_000, "Resume exceeds 4 MB.", 413)
    try:
        profile = media.resume(file.filename, data)
    except ImportError:
        raise HTTPException(
            503, "PDF reader unavailable. Install pypdf or upload DOCX or TXT."
        )
    except Exception:
        raise HTTPException(
            422, "Use a readable text PDF (up to 12 pages), DOCX or TXT."
        )
    with engine.begin() as db:
        db.execute(update(users).where(users.c.id == u.id).values(profile=profile))
    return profile


@app.delete("/api/resume")
def forget(u=Depends(candidate)):
    with engine.begin() as db:
        db.execute(update(users).where(users.c.id == u.id).values(profile={}))
    return {}


@app.post("/api/interview/transcribe")
def transcribe(audio: UploadFile = File(...), tone: bool = False, u=Depends(candidate)):
    data = audio.file.read(12_000_001)
    require(len(data) <= 12_000_000, "Clip exceeds 12 MB.", 413)
    try:
        return media.transcribe(data, tone)
    except (ImportError, RuntimeError, OSError) as e:
        raise HTTPException(
            503,
            "Local speech model unavailable. Check speech setup or type your answer.",
        ) from e
    except Exception:
        raise HTTPException(422, "Use a clear recording between 1 and 180 seconds.")


class Setup(Input):
    role: str = Field(min_length=2, max_length=90)
    mode: str = "Technical"
    job: str = Field(default="", max_length=6000)
    count: int = Field(default=5, ge=1, le=12)
    minutes: int = Field(default=15, ge=1, le=120)
    level: int = Field(default=0, ge=0, le=2)
    adaptive: bool = True
    topics: list[str] = Field(default_factory=list, max_length=14)
    rubric: list[int] = Field(default_factory=list, max_length=6)


def active_state(row):
    s = row.state
    q = s["question"]
    if q and s["cfg"]["mode"] == "HR" and q["topic"] not in bank.SOFT:
        # Older interviews can have a technical question waiting. Replace only
        # the pending prompt, leaving the timer and submitted answers intact.
        s["question"] = bank.choose(s["cfg"], s["profile"], s["history"])
    return s


def visible(row):
    s = active_state(row)
    return dict(
        id=row.id,
        started=row.started,
        revision=row.revision,
        role=s["cfg"]["role"],
        mode=s["cfg"]["mode"],
        count=s["cfg"]["count"],
        done=len(s["history"]),
        question=s["question"],
        expires=s["expires"],
        score=s.get("score"),
        shared=bool(row.reviewer),
        match=s["match"],
        gaps=s["gaps"],
    )


def prepare(data, u):
    cfg = data.model_dump()
    require(data.mode in bank.MODES, "Unknown interview mode.")
    cfg["rubric"] = data.rubric or PRESETS.get(data.mode, DEFAULT)
    w = cfg["rubric"]
    require(
        len(w) == 6 and min(w) >= 0 and sum(w) == 100,
        "Six nonnegative weights must total 100.",
    )
    skills = [] if data.mode == "HR" else bank.skills(data.role + " " + data.job)
    profile = {k: u.profile.get(k, []) for k in ("skills", "projects", "experience")}
    require(data.mode != "Resume" or u.profile, "Upload a resume first.")
    pool = bank.topics(cfg, profile)
    require(set(data.topics) <= set(pool), "Invalid topic for this mode.")
    require(
        data.count <= len(set(pool)) * 3,
        f"Choose up to {len(set(pool)) * 3} questions for these topics.",
    )
    cfg.pop("job")
    cfg["pool"] = list(dict.fromkeys(pool))
    return cfg, profile, skills


@app.post("/api/interview/plan")
def plan(data: Setup, u=Depends(candidate)):
    cfg, profile, skills = prepare(data, u)
    return dict(
        mode=data.mode,
        role=data.role,
        level=data.level,
        count=data.count,
        minutes=data.minutes,
        adaptive=data.adaptive,
        pool=cfg["pool"],
        rubric=cfg["rubric"],
        model=model_info(),
        profile=with_suggestion(u.profile),
        matched=[k for k in skills if k in profile["skills"]],
    )


@app.post("/api/interview/create")
def create(data: Setup, u=Depends(candidate)):
    cfg, profile, skills = prepare(data, u)
    cfg["rotation"] = secrets.randbelow(len(cfg["pool"]))
    cfg["priority"] = list(dict.fromkeys(skills + profile["skills"]))
    if data.mode == "HR":
        with engine.connect() as db:
            cfg["opening"] = db.scalar(
                select(func.count())
                .select_from(runs)
                .where(
                    runs.c.owner == u.id,
                    runs.c.state["cfg"]["mode"].as_string() == "HR",
                )
            )
    # Freeze priorities and project context without storing the job description.
    state = dict(
        cfg=cfg,
        profile=profile,
        history=[],
        question=bank.choose(cfg, profile, []),
        expires=now() + 60 * data.minutes,
        match=[k for k in skills if k in profile["skills"]],
        gaps=[k for k in skills if k not in profile["skills"]],
    )
    uid = secrets.token_hex(16)
    with engine.begin() as db:
        db.execute(
            insert(runs).values(
                id=uid, owner=u.id, started=now(), revision=0, state=state
            )
        )
        return visible(getrow(db, uid, u))


def getrow(db, uid, u, review=False):
    access = (
        runs.c.reviewer == u.id
        if review and u.role == "reviewer"
        else runs.c.owner == u.id
    )
    row = db.execute(select(runs).where(runs.c.id == uid, access)).mappings().first()
    require(row, "Interview unavailable.", 404)
    return row


@app.get("/api/interview/questions")
def questions(id: str, u=Depends(candidate)):
    with engine.connect() as db:
        return visible(getrow(db, id, u))


class Speech(Input):
    text: str = Field(max_length=8000)
    seconds: float = Field(ge=0, le=181)
    wpm: int = Field(ge=0, le=5000)
    pauses: int = Field(ge=0, le=1000)
    pause_seconds: float = Field(ge=0, le=181)
    confidence: float = Field(ge=0, le=1)
    clipped_percent: float = Field(ge=0, le=100)


class Answer(Input):
    id: str
    revision: int = Field(ge=0)
    text: str = Field(default="", max_length=8000)
    speech: Speech | None = None
    finish: bool = False


def breakdown(history, key):
    return {
        t: round(mean(a["score"] for a in history if a[key] == t), 1)
        for t in dict.fromkeys(a[key] for a in history)
    }


@app.post("/api/evaluate/answer")
def preview(data: Answer, u=Depends(candidate)):
    with engine.connect() as db:
        row = getrow(db, data.id, u)
        s = active_state(row)
        require(
            row.revision == data.revision and s["question"] and now() < s["expires"],
            "Inactive question.",
            409,
        )
        require(data.text, "Type a response first.")
        return evaluate(s["question"]["id"], data.text, s["cfg"]["rubric"])


@app.post("/api/interview/answer")
def answer(data: Answer, u=Depends(candidate)):
    with engine.begin() as db:
        row = getrow(db, data.id, u)
        s = active_state(row)
        require(
            row.revision == data.revision and s["question"],
            "Already answered. Refresh the session.",
            409,
        )
        h = s["history"]
        cfg = s["cfg"]
        expired = now() >= s["expires"]
        if not expired and data.text:
            q = s["question"]
            result = evaluate(q["id"], data.text, cfg["rubric"])
            speech = data.speech.model_dump() if data.speech else None
            if speech:
                speech["edit_rate"] = media.wer(data.text, speech.pop("text"))
            h.append(dict(**q, **result, text=data.text, speech=speech))
        else:
            require(expired or data.finish, "Type a response or end the session.")
        if expired or data.finish or len(h) == cfg["count"]:
            s.update(
                question=None,
                score=round(mean(a["score"] for a in h), 1) if h else 0,
                ended=now(),
                expired=expired,
            )
            s.pop("profile", None)
        else:
            s["question"] = bank.choose(cfg, s["profile"], h)
        changed = db.execute(
            update(runs)
            .where(runs.c.id == row.id, runs.c.revision == row.revision)
            .values(state=s, revision=row.revision + 1)
        )
        require(changed.rowcount == 1, "Session updated elsewhere. Refresh.", 409)
        if not s["question"]:
            completed.inc()
        if not expired and data.text:
            answers.inc()
        return visible(getrow(db, row.id, u))


@app.get("/api/candidate/progress")
def history(u=Depends(current)):
    access = runs.c.owner == u.id if u.role == "candidate" else runs.c.reviewer == u.id
    with engine.connect() as db:
        rows = db.execute(
            select(runs, users.c.name)
            .join(users, runs.c.owner == users.c.id)
            .where(access)
            .order_by(runs.c.started.desc(), runs.c.id)
        ).mappings()
        return [
            dict(
                **visible(r), name=r.name, skills=breakdown(r.state["history"], "topic")
            )
            for r in rows
        ]


@app.get("/api/interview/{uid}/report")
def report(uid: str, u=Depends(current)):
    with engine.connect() as db:
        row = getrow(db, uid, u, True)
        name = db.scalar(select(users.c.name).where(users.c.id == row.owner))
    s = row.state
    require(not s["question"], "Finish the interview first.", 409)
    history = s["history"]
    totals = breakdown(history, "topic")
    return dict(
        **visible(row),
        name=name,
        history=history,
        skills=totals,
        weights=s["cfg"]["rubric"],
        expired=s["expired"],
        ended=s["ended"],
        strengths=[k for k, v in totals.items() if v >= 70],
        practice=[k for k, v in totals.items() if v < 70],
        dimensions={d: round(mean(a["parts"][d] for a in history)) for d in DIM}
        if history
        else {},
    )


class Grant(Input):
    code: str = Field(max_length=32)


@app.put("/api/interview/{uid}/share")
def share(uid: str, data: Grant, u=Depends(candidate)):
    with engine.begin() as db:
        row = getrow(db, uid, u)
        require(row.state["question"] is None, "Complete the session first.")
        reviewer = None
        if data.code:
            reviewer = db.scalar(
                select(users.c.id).where(
                    users.c.role == "reviewer", users.c.code == data.code
                )
            )
            require(reviewer, "Check the reviewer code.", 404)
        db.execute(update(runs).where(runs.c.id == uid).values(reviewer=reviewer))
    return {"shared": bool(reviewer)}


@app.delete("/api/interview/{uid}")
def remove(uid: str, u=Depends(candidate)):
    with engine.begin() as db:
        getrow(db, uid, u)
        db.execute(delete(runs).where(runs.c.id == uid))
    return {"ok": True}


@app.get("/api/courses")
def course(u=Depends(candidate)):
    with engine.connect() as db:
        rows = db.execute(
            select(lesson_progress).where(lesson_progress.c.owner == u.id)
        ).mappings()
        stages = {(r.track, r.lesson): r.stage for r in rows}
    return {
        lang: [
            dict(
                title=lesson.title,
                stage=stages.get((lang, i), 0),
                unlocked=i == 0 or stages.get((lang, i - 1)) == 3,
            )
            for i, lesson in enumerate(ls)
        ]
        for lang, ls in learning.TRACKS.items()
    }


class Practice(Input):
    action: Literal["open", "read", "quiz", "code"]
    choices: list[int] = Field(default_factory=list, max_length=4)
    code: str = Field(default="", max_length=200)


@app.post("/api/courses/{lang}/{index}")
def practice(lang: str, index: int, data: Practice, u=Depends(candidate)):
    track = learning.TRACKS.get(lang, [])
    require(0 <= index < len(track), "Lesson unavailable.", 404)
    item = track[index]
    t = lesson_progress
    owner = (t.c.owner == u.id) & (t.c.track == lang)
    with engine.begin() as db:
        record = owner & (t.c.lesson == index)
        if index:
            previous = db.scalar(
                select(t.c.stage).where(owner, t.c.lesson == index - 1)
            )
            require(previous == 3, "Finish the previous lesson first.", 409)
        saved = db.scalar(select(t.c.stage).where(record)) or 0
        stage = saved
        result = dict(
            title=item.title,
            body=item.body,
            example=item.example,
            walkthrough=item.walkthrough,
        )
        if data.action == "read":
            stage = max(stage, 1)
        if data.action == "quiz":
            require(stage >= 1, "Read the lesson first.", 409)
            require(
                len(data.choices) == len(item.quiz)
                and all(0 <= i < 3 for i in data.choices),
                "Answer both questions.",
            )
            marks = [
                dict(correct=q["options"][i] == q["answer"], why=q["explanation"])
                for q, i in zip(item.quiz, data.choices)
            ]
            result["marks"] = marks
            if all(m["correct"] for m in marks):
                stage = max(stage, 2)
        if data.action == "code":
            require(stage >= 2, "Pass the knowledge check first.", 409)
            try:
                cases = learning.check_code(lang, item, data.code)
            except ValueError as e:
                raise HTTPException(422, str(e)) from None
            result["cases"] = cases
            if all(c["passed"] for c in cases):
                stage = 3
        if stage > saved:
            if saved:
                db.execute(
                    update(t).where(record, t.c.stage < stage).values(stage=stage)
                )
            else:
                try:
                    db.execute(
                        insert(t).values(
                            owner=u.id, track=lang, lesson=index, stage=stage
                        )
                    )
                except IntegrityError:
                    raise HTTPException(
                        409, "Lesson already updated. Reopen it to resume."
                    )
        result["stage"] = stage
        if stage >= 1:
            result["quiz"] = [
                dict(question=q["question"], options=q["options"]) for q in item.quiz
            ]
        if stage >= 2:
            result.update(task=item.task, template=item.template, sample=item.cases[0])
        return result


@app.get("/api/courses/{lang}/review")
def review(lang: str, u=Depends(candidate)):
    require(lang in learning.TRACKS, "Unknown course.", 404)
    t = lesson_progress
    with engine.connect() as db:
        passed = db.execute(
            select(t).where(t.c.owner == u.id, t.c.track == lang, t.c.stage == 3)
        ).all()
    require(
        len(passed) == len(learning.TRACKS[lang]),
        "Complete all lessons to unlock the final review.",
        409,
    )
    return courses[lang]


app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
