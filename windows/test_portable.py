"""Run the real Windows executable from a folder with spaces using disposable data."""
from io import BytesIO
from pathlib import Path
import os
import queue
import subprocess
import sys
import threading

import httpx
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "dist" / "SkillUp"
AUDIO = ROOT / "test-speech.wav"

def prepare_audio():
    import av
    # Use an ordinary English speech fixture, converted into a supported WAV.
    with av.open(str(ROOT / "test-speech.flac")) as src, av.open(str(AUDIO), "w") as dst:
        audio = dst.add_stream("pcm_s16le", rate=16000)
        audio.layout = "mono"
        for frame in src.decode(audio=0):
            for packet in audio.encode(frame):
                dst.mux(packet)
        for packet in audio.encode(None):
            dst.mux(packet)

def exercise(url):
    with httpx.Client(base_url=url, trust_env=False, timeout=90) as client:
        assert client.get("/health").json()["ok"]
        assert "Smart Interview Evaluator" in client.get("/").text
        for path in ("/app.js", "/studio.js", "/learn.js", "/style.css"):
            assert client.get(path).status_code == 200
        account = dict(name="Build test", email="test@example.test", password="temporary-password")
        reg = client.post("/api/auth/register", json=account).raise_for_status()
        client.headers["Authorization"] = "Bearer " + reg.json()["token"]
        pdf = BytesIO()
        doc = Canvas(pdf)
        doc.drawString(72, 750, "Build Test")
        doc.drawString(72, 730, "Projects: Weather Service")
        doc.drawString(72, 710, "Skills: Python and Linux")
        doc.save()
        res = client.post("/api/resume/upload", files={"file": ("test.pdf", pdf.getvalue())})
        assert "Python" in res.raise_for_status().json()["skills"]
        session = client.post("/api/interview/create",json={
            "role": "Python developer", "mode": "Resume", "count": 1,
        }).raise_for_status().json()
        assert "Weather Service" in session["question"]["prompt"]
        res = client.post("/api/interview/transcribe", files={"audio": ("spoken.wav", AUDIO.read_bytes())})
        assert res.status_code == 200, res.text
        speech = res.json()
        assert "country" in speech["text"].lower() and speech["wpm"] > 0, speech
        result = client.post("/api/interview/answer", json={
            "id":session["id"], "revision":session["revision"], "text":speech["text"], "speech":speech
        }).raise_for_status().json()
        assert result["done"] == 1
        report = client.get("/api/interview/"+session["id"]+"/report").raise_for_status().json()
        assert report["history"][0]["speech"]["wpm"] > 0
        assert len(client.get("/api/courses").json()) == 4
        assert len(client.get("/api/candidate/progress").json()) == 1
        assert report["history"][0]["model"]["domain"] == "technical"
        suggestion = client.get("/api/me").json()["profile"]["suggestion"]
        plan = dict(role=suggestion["role"], mode="HR", count=1)
        assert client.post("/api/interview/plan", json=plan).json()["pool"][0] == "Motivation"
        assert len(client.get("/api/candidate/progress").json()) == 1
        hr = client.post("/api/interview/create", json=plan).raise_for_status().json()
        assert hr["question"]["topic"] == "Motivation"
        draft = client.post("/api/evaluate/answer", json={
            "id":hr["id"], "revision":0, "text":"I enjoy the work and want to learn in this role."
        }).raise_for_status().json()
        assert draft["model"]["domain"] == "hr" and draft["model"]["points"] > 0
        lesson = "/api/courses/python/0"
        assert "quiz" not in client.post(lesson, json={"action":"open"}).json()
        quiz = client.post(lesson, json={"action":"read"}).json()["quiz"]
        choices = [q["options"].index(v) for q,v in zip(quiz, ["14","**"])]
        assert client.post(lesson, json={"action":"quiz","choices":choices}).json()["stage"] == 2
        assert client.post(lesson, json={"action":"code","code":"price*qty+5"}).json()["stage"] == 3
        print("Confirmed packaged HR and technical models, planning, lessons, quiz and coding lab.")
        print("Packaged app passed login, PDF, resume question, offline speech, grading, report and history.")

def verify_launch():
    # Exercise an extraction path and start from outside the repo, without developer tools.
    moved = ROOT / "Portable Test Folder" / "SkillUp"
    moved.parent.mkdir(exist_ok=False)
    PACKAGE.rename(moved)
    env = {k:v for k,v in os.environ.items() if k.upper() not in (
        "PYTHONPATH","PYTHONHOME","WHISPER_MODEL","TEST_AUDIO","HF_HOME","DATABASE_URL"
    )}
    env["PATH"] = os.environ["SystemRoot"] + r"\System32;" + os.environ["SystemRoot"]
    proc = subprocess.Popen([str(moved / "SkillUp.exe"), "--self-test"], cwd=moved.parent,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", env=env)
    events = queue.Queue()
    def watch():
        for line in proc.stdout:
            print(line.rstrip(),flush=True)
            if line.startswith("SkillUp is ready at http://127.0.0.1:"):
                events.put(line.split()[-1])
        events.put(None)
    reader = threading.Thread(target=watch, daemon=True)
    reader.start()
    try:
        url = events.get(timeout=75)
        if not url:
            raise RuntimeError("The packaged app exited during startup")
        exercise(url)
    finally:
        if proc.poll() is None:
            proc.stdin.write("\n")
            proc.stdin.flush()
        proc.wait(timeout=45)
        reader.join(timeout=5)
        moved.rename(PACKAGE)
    assert proc.returncode == 0
    assert not (PACKAGE / "data").exists()
    assert not list(PACKAGE.rglob("*.db"))

if __name__ == "__main__":
    if sys.argv[1:] == ["--audio"]:
        prepare_audio()
    else:
        verify_launch()
