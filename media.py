"""Bounded document parsing and optional local-only audio inference."""

import io
import os
import re
import zipfile
from functools import lru_cache
from threading import Lock
from defusedxml import ElementTree
from bank import skills


def resume(name, data):
    ext = name.lower().split(".")[-1]
    if ext == "docx":
        with zipfile.ZipFile(io.BytesIO(data)) as doc:
            member = doc.getinfo("word/document.xml")
            if member.file_size > 4_000_000:
                raise ValueError
            tree = ElementTree.fromstring(doc.read(member))
            text = "\n".join(
                "".join(t.text or "" for t in p.findall(".//{*}t"))
                for p in tree.findall(".//{*}p")
            )
    elif ext == "pdf" and data.startswith(b"%PDF"):
        from pypdf import PdfReader

        doc = PdfReader(io.BytesIO(data))
        if doc.is_encrypted or len(doc.pages) > 12:
            raise ValueError
        text = "\n".join(p.extract_text() or "" for p in doc.pages)
    elif ext == "txt":
        text = data.decode("utf-8-sig")
    else:
        raise ValueError
    lines = [s.strip(" \r\t•-")[:170] for s in text.splitlines() if s.strip()]
    if not lines or "\0" in text:
        raise ValueError
    fields = {
        "education": "education|qualifications?",
        "projects": "(?:academic |personal )?projects?",
        "certifications": "certificates?|certifications?",
        "experience": "(?:work |professional )?experience|internships?",
        "interests": "interests?|hobbies",
        "technologies": "(?:technical )?skills|languages|technologies",
    }
    profile = {k: [] for k in fields}
    current = None
    for line in lines:
        for key, pat in fields.items():
            match = re.match(r"^(?:" + pat + r")\s*(?::\s*|$)", line, re.I)
            if match:
                current = key
                line = line[match.end() :]
                break
        if current and line and len(profile[current]) < 5:
            profile[current].append(line)
    profile.update(
        name=re.sub(r"(?i)^name\s*[:\-]\s*", "", lines[0])[:80], skills=skills(text)
    )
    profile["suggestion"] = suggest(profile, lines)
    return profile


def suggest(profile, lines=()):
    """Use explicit titles when available. Distinguish inferred settings from CV text."""
    known = profile.get("skills", [])
    roles = {
        "Cybersecurity": "Security analyst",
        "CI/CD": "DevOps engineer",
        "Docker": "DevOps engineer",
        "Machine learning": "Machine learning engineer",
        "Networking": "Network engineer",
        "Python": "Python developer",
        "Java": "Java developer",
        "JavaScript": "JavaScript developer",
        "C": "C developer",
        "Databases": "Database developer",
        "Linux": "Systems administrator",
    }
    inferred = next(
        (title for skill, title in roles.items() if skill in known), "Graduate trainee"
    )
    explicit = next(
        (
            re.sub(
                r"(?i)^(?:target |desired |job )?(?:role|title|position)\s*[:\-]\s*",
                "",
                s,
            )
            for s in lines
            if re.match(
                r"(?i)^(?:target |desired |job )?(?:role|title|position)\s*[:\-]", s
            )
        ),
        None,
    )
    title = next(
        (
            s
            for s in lines[:7]
            if len(s) <= 70
            and ":" not in s
            and "@" not in s
            and re.search(
                r"(?i)\b(engineer|developer|analyst|designer|intern|manager|administrator|consultant|scientist|specialist|executive|recruiter)\b",
                s,
            )
        ),
        None,
    )
    role = (explicit or title or inferred).strip()[:90]
    if len(role) < 2:
        role = inferred
    years = max(
        [0]
        + [
            int(y)
            for y in re.findall(
                r"(?i)\b(\d{1,2})\+?\s*(?:years?|yrs?)\b", " ".join(lines)
            )
        ]
    )
    level = (
        2
        if years >= 5 or re.search(r"(?i)\b(senior|lead|principal)\b", role)
        else int(years >= 2)
    )
    mode = (
        "HR" if re.search(r"(?i)\b(hr|human resources|recruiter)\b", role) else "Resume"
    )
    brief = []
    for k in (
        "skills",
        "technologies",
        "projects",
        "experience",
        "education",
        "certifications",
        "interests",
    ):
        if profile.get(k):
            brief.append(k.title() + ": " + ", ".join(profile[k][:3]))
    topics = list(dict.fromkeys(["Project"] + known + ["Behavioral"]))
    return dict(
        role=role,
        role_source="resume" if explicit or title else "suggested",
        level=level,
        mode=mode,
        count=min(5 + level * 2, len(topics) * 3),
        minutes=15 + level * 5,
        brief="\n".join(brief)[:3000],
        topics=topics,
    )


def wer(reference, transcript):
    a, b = [re.findall(r"[\w']+", t.lower()) for t in (reference, transcript)]
    if not a or len(a) > 1000 or len(b) > 1000:
        return None
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row = row, [i]
        for j, y in enumerate(b, 1):
            row.append(min(prev[j] + 1, row[-1] + 1, prev[j - 1] + (x != y)))
    return round(row[-1] / len(a), 3)


@lru_cache
def recognizer():
    from faster_whisper import WhisperModel

    return WhisperModel(
        os.getenv("WHISPER_MODEL", "base"),
        device="cpu",
        compute_type="int8",
        local_files_only=os.getenv("ALLOW_MODEL_DOWNLOAD") != "1",
    )


@lru_cache
def tone_model():
    from transformers import pipeline

    return pipeline(
        "audio-classification",
        model=os.environ["SER_MODEL"],
        device=-1,
        model_kwargs={"local_files_only": True, "use_safetensors": True},
    )


audio_lock = Lock()


def transcribe(data, tone=False):
    import av
    import numpy as np

    # Decode only individual audio containers, never remote playlists.
    with av.open(
        io.BytesIO(data),
        options={
            "format_whitelist": "wav,mp3,matroska,webm,ogg,mov,mp4,m4a,3gp,3g2,mj2"
        },
    ) as src:
        resample = av.audio.resampler.AudioResampler(
            format="fltp", layout="mono", rate=16000
        )
        pieces, total = [], 0
        for frame in src.decode(audio=0):
            for f in resample.resample(frame):
                total += f.samples
                if total > 16000 * 180:
                    raise ValueError
                pieces.append(f.to_ndarray().ravel())
    if total < 4000:
        raise ValueError
    samples = np.concatenate(pieces)
    if not np.isfinite(samples).all() or np.max(np.abs(samples)) < 0.001:
        raise ValueError
    with audio_lock:
        segments, _ = recognizer().transcribe(
            samples, language="en", beam_size=2, word_timestamps=True
        )
        segments = list(segments)
        words = [w for s in segments for w in (s.words or [])]
        if not words:
            raise ValueError
        duration = total / 16000
        gaps = [
            b.start - a.end for a, b in zip(words, words[1:]) if b.start - a.end >= 0.65
        ]
        result = dict(
            text="".join(s.text for s in segments).strip(),
            seconds=round(duration, 2),
            wpm=round(60 * len(words) / duration),
            pauses=len(gaps),
            pause_seconds=round(sum(gaps), 2),
            confidence=round(sum(w.probability for w in words) / len(words), 3),
            clipped_percent=round(float(np.mean(np.abs(samples) >= 0.99)) * 100, 2),
        )
        if tone and os.getenv("SER_MODEL"):
            # Display once to the speaker. Never stored or included in reports.
            result["tone"] = tone_model()(samples[:160000], top_k=1)[0]["label"]
        return result
