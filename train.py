"""Reproducible project-owned classifier. No candidate data or network calls."""

from math import exp
import json
from evaluate import features, MODEL, BANK, SOFT


def samples(bank):
    for q in bank:
        groups = q.concepts
        for j in range(max(map(len, groups))):
            a, b, c = [g[j % len(g)] for g in groups]
            for response, y in [
                ("First " + a + ", then " + b + ", finally " + c, 1),
                (a + " because " + b + " and " + c, 1),
                (a + ", " + c, 1),
                (b + " then " + c, 1),
                (a, 0),
                (c, 0),
                ("I do not use " + a + ", not " + b, 0),
                ("I would never use " + c + " even with " + a + " and " + b, 0),
                (a + " " + a + " " + a, 0),
                (q.prompt, 0),
                ("I am unsure about this topic", 0),
            ]:
                x, _ = features(q, response)
                yield [1, *x], y


def fit(rows):
    w = [0.0] * len(rows[0][0])
    for _ in range(500):
        grad = [0.0] * len(w)
        for x, y in rows:
            error = 1 / (1 + exp(-sum(a * b for a, b in zip(w, x)))) - y
            for i, v in enumerate(x):
                grad[i] += error * v
        w = [
            v - 1.5 * (g / len(rows) + (0.001 * v if i else 0))
            for i, (v, g) in enumerate(zip(w, grad))
        ]
    return [round(v, 8) for v in w]


if __name__ == "__main__":
    technical = list(samples([q for q in BANK if q.topic not in SOFT]))
    hr = list(samples([q for q in BANK if q.topic in SOFT]))
    data = dict(
        version=2,
        method="logistic regression",
        examples=len(technical) + len(hr),
        inputs=[
            "bias",
            "complete_fraction",
            "mean_overlap",
            "negation",
            "distinct_length",
            "diversity",
        ],
        technical=dict(examples=len(technical), coefficients=fit(technical)),
        hr=dict(examples=len(hr), coefficients=fit(hr)),
    )
    MODEL.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8", newline="\n")
    print(data)
