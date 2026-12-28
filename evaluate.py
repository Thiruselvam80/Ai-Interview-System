"""Small, inspectable rubric classifier with no ML runtime dependency."""

import json
import math
import re
from pathlib import Path
from functools import lru_cache
import os
from bank import BANK

ROOT = Path(__file__).parent
DIM = ["Correctness", "Relevance", "Completeness", "Reasoning", "Clarity", "Structure"]
DEFAULT = [35, 20, 15, 15, 10, 5]
PRESETS = {"Coding": [40, 15, 10, 25, 5, 5], "HR": [15, 20, 20, 15, 15, 15]}
MODEL = ROOT / "weights.json"


def tokens(s):
    s = re.sub(r"\bsyn[\s-]+ack\b", "synack", s.lower())
    s = re.sub(r"\b(can't|cannot|doesn't|don't|isn't|never|won't)\b", "not", s)
    s = re.sub(r"\b(acknowledgment|acknowledgement)\b", "ack", s)
    s = re.sub(
        r"\b(queries|statements|packets|tests|values|versions|logs|files|changes|updates|parameters|layers|checks|workers|records|requests)\b",
        lambda m: m[0][:-1],
        s,
    )
    return re.findall(r"[a-z0-9_]+", s)


def evidence(group, words):
    best, fragment, negative = 0, "", False
    for alias in group:
        target = tokens(alias)
        # Match a compact span, permitting connecting words and inflections.
        for i, w in enumerate(words):
            if w not in target:
                continue
            span = words[i : i + len(target) + 3]
            found = [span.index(t) for t in set(target) if t in span]
            end = i + max(found) + 1
            ratio = len(found) / len(set(target))
            if ratio > best:
                best, fragment = ratio, " ".join(words[i:end])
                context = words[max(i - 2, 0) : end]
                negative = any(
                    t in context for t in ("not", "without", "no", "incorrect")
                )
                if "avoid" in context and group[0] == "parameterized queries":
                    negative = True
    return best, fragment, negative


def features(q, answer):
    words = tokens(answer)
    ev = [evidence(g, words) for g in q.concepts]
    if q.topic == "Networking" and q.level == 0:
        seq = [w for w in words if w in ("syn", "synack", "ack")]
        if seq == ["syn", "synack", "ack"]:
            ev = [(1, w, neg) for w, (_, _, neg) in zip(seq, ev)]
        elif not seq and re.search(r"\b(?:three|3)[ -]way handshake\b", answer, re.I):
            ev[0] = (1, "three-way handshake", "not" in words)
        elif len(seq) == 3 and set(seq) == {"syn", "synack", "ack"}:
            ev = [(v, s, True) for v, s, _ in ev]
        elif "syn" in words:
            ev[0] = (1, "syn", ev[0][2])
        if "ack" in words and "synack" in words and not all(item[2] for item in ev):
            ev[2] = (1, "ack", ev[2][2])
    supported = [v if not neg else 0 for v, _, neg in ev]
    unique = len(set(words)) / max(1, len(words))
    x = [
        sum(v >= 0.99 for v in supported) / 3,
        sum(supported) / 3,
        sum(neg for _, _, neg in ev) / 3,
        min(1, len(set(words)) / 8),
        unique,
    ]
    return x, ev


@lru_cache
def weights():
    return json.loads(MODEL.read_text())["coefficients"]


def probability(x):
    w = weights()
    return 1 / (1 + math.exp(-w[0] - sum(a * b for a, b in zip(x, w[1:]))))


def grammar(s):
    rules = [
        (r"\bi (?:is|are)\b", "Use “I am” with the subject “I”."),
        (
            r"\b(?:he|she|it) (?:are|have|do)\b",
            "Check singular subject and verb agreement.",
        ),
        (
            r"\b(?:they|we|you) (?:is|has|was)\b",
            "Check plural subject and verb agreement.",
        ),
        (r"\b(?:did|didn.t) (?:went|saw|made|had)\b", "Use the base verb after “did”."),
        (r"\b(\w+)\s+\1\b", "Remove the repeated word if unintended."),
    ]
    return [msg for pat, msg in rules if re.search(pat, s, re.I)]


@lru_cache
def encoder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        os.environ["EMBEDDING_MODEL"], device="cpu", local_files_only=True
    )


def evaluate(idx, answer, rubric=DEFAULT):
    q = BANK[idx]
    x, ev = features(q, answer)
    hits, missing, conflicts = [], [], []
    for group, (value, fragment, neg) in zip(q.concepts, ev):
        if value == 1 and not neg:
            hits.append([group[0], fragment])
        else:
            missing.append(group[0])
            if neg and value == 1:
                conflicts.append(fragment)
    p = probability(x)
    issues = grammar(answer)
    words = tokens(answer)
    flow = bool(
        set(words)
        & set(
            "because therefore since then first finally so if when by example result".split()
        )
    )
    steps = len(re.findall(r"[.,;:\n]", answer)) >= 2 or flow
    cap = min(1, x[0] * 2 + x[1] * 0.30)
    similarity = None
    relevance = (0.6 * p + 0.4 * min(1, 1.6 * x[1])) * cap
    if os.getenv("EMBEDDING_MODEL"):
        reference = ". ".join(g[0] for g in q.concepts)
        a, b = encoder().encode([answer, reference], normalize_embeddings=True)
        similarity = round(max(0.0, min(1.0, float(a @ b))), 3)
        relevance = 0.7 * relevance + 0.3 * similarity
    scores = [
        100 * (0.65 * x[0] + 0.35 * p) * cap,
        100 * relevance,
        100 * x[0],
        (65 * x[0] + 20 * flow + 15 * steps) * cap,
        max(0, 100 * x[4] - 15 * len(issues)) * cap,
        (45 * x[0] + 30 * steps + 25 * flow) * cap,
    ]
    parts = dict(zip(DIM, map(round, scores)))
    total = round(sum(a * b for a, b in zip(parts.values(), rubric)) / 100, 1)
    tip = (
        "Explain " + missing[0] + " and give an example."
        if missing
        else "All three concepts covered. Try explaining a trade-off."
    )
    if conflicts:
        tip = (
            "Check possible negation or ordering around “" + conflicts[0] + "”. " + tip
        )
    return dict(
        score=total,
        parts=parts,
        matched=hits,
        missing=missing,
        review=conflicts,
        grammar=issues,
        feedback=tip,
        fillers=len(re.findall(r"\b(?:um+|uh+|actually|you know)\b", answer, re.I)),
        model_probability=round(p, 4),
        semantic_similarity=similarity,
    )
