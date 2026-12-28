"""Curated rubrics. Each line contains one prompt and three concepts with paraphrases."""

from dataclasses import dataclass
import re
import os
from functools import lru_cache


@dataclass(frozen=True)
class Question:
    topic: str
    level: int
    prompt: str
    concepts: list[list[str]]


BANK = []


def topic(name, rows):
    for level, line in enumerate(rows.strip().splitlines()):
        prompt, *groups = line.split("|")
        assert len(groups) == 3
        BANK.append(Question(name, level, prompt, [g.split("/") for g in groups]))


topic(
    "Networking",
    """
How does TCP establish a connection? Walk through the packets.|client sends SYN/initial SYN/synchronize|server replies SYN-ACK/SYN ACK/synchronize acknowledge|final ACK/client acknowledges/acknowledgement from client
A site opens by IP but fails by name. How would you isolate the cause?|DNS resolution/name lookup/resolve domain|check DNS records/nslookup/dig/inspect resolver|cache expiry/flush cache/TTL/cached entry
How would you diagnose intermittent latency between two services?|measure round trip time/latency percentiles/RTT|packet loss/retransmissions/dropped packets|compare traces/trace route/traceroute/network path
""",
)
topic(
    "Cybersecurity",
    """
What is SQL injection and how would you prevent it?|untrusted input/user input/malicious input|changes query logic/unsafe query construction/string concatenation/manipulate database query|parameterized queries/prepared statements/bind parameters
A colleague reports a suspicious message. How would you handle it?|verify sender/check domain/inspect headers|report to security/escalate/alert security|quarantine message/isolate email/block sender
How would you limit the impact of a leaked service credential and verify recovery?|revoke credential/rotate secret/disable key|audit logs/review access/check activity|least privilege/restrict permissions/minimum access
""",
)
topic(
    "Linux",
    """
Explain file permissions in Linux. How would you choose them?|owner group others/user group world|read write execute/rwx|least privilege/minimum permissions/restrict access
A service stopped after a reboot. What would you check first and why?|systemctl status/service status|journalctl/service logs/system logs|enable service/boot dependencies/startup configuration
A host is almost out of disk space. How do you recover safely?|df/filesystem usage/disk usage|du/large files/directory sizes|log rotation/rotate logs/archive files/cleanup policy
""",
)
topic(
    "Docker",
    """
How do an image and a container differ?|read only image/immutable template/image layers|running instance/isolated process/instantiated image|writable layer/ephemeral changes/temporary storage
How would you reduce a container image while preserving reproducible builds?|multi stage build/separate build stage|small base image/slim image/minimal base|pin versions/lock dependencies/pinned digest
How do you roll out a new container without interrupting requests?|readiness probes/health checks|rolling update/gradual rollout/blue green|rollback/revert version/previous image
""",
)
topic(
    "CI/CD",
    """
Explain a CI pipeline for a pull request.|source control/git commit/checkout|automated tests/run tests/unit tests|build artifact/package application/compile
How would you investigate and reverse a broken deployment?|check logs/inspect metrics/monitor errors|rollback/revert release/restore previous version|verify recovery/smoke test/health check
Design a release process that reduces risk when changing a database schema.|backward compatible/expand contract/additive migration|backfill data/data migration/copy records|monitor errors/rollback plan/revert safely
""",
)
topic(
    "Python",
    """
When would you choose a tuple instead of a list?|tuple immutable/cannot change tuple/fixed sequence|mutable list/modify list/change list|dictionary key/hashable/fixed record
How does a generator handle a file too large for memory?|yield/lazy evaluation|one line at a time/stream records/iterate lines|bounded memory/save memory/constant space
How would you speed up many independent network calls in Python safely?|asyncio/async await/thread pool|limit concurrency/semaphore/bounded workers|timeout/retry policy/error handling
""",
)
topic(
    "Algorithms",
    """
Explain how to detect duplicates in a list efficiently.|set/hash table/seen values|check membership/already seen/contains|linear time/O(n)/single pass
How would you find a target in a sorted array without scanning it all?|binary search/middle element/midpoint|halve search space/discard half/left or right|logarithmic/O(log n)/log n
Design an LRU cache with constant-time lookups and eviction.|hash map/dictionary/hash table|doubly linked list/ordered dict/linked nodes|evict least recently used/remove oldest/move to front
""",
)
topic(
    "Databases",
    """
What is a database index and when would you use one?|faster lookups/speed up reads/avoid full scan|extra storage/more disk space|slower writes/update cost/insert overhead
Why use a transaction for a transfer between accounts?|debit and credit/two updates/both accounts|atomicity/all or nothing/atomic operation|rollback/undo changes/revert failure
Two clients update the same record at once. How do you prevent lost updates?|race condition/concurrent writes/stale read|row lock/version check/optimistic locking|retry transaction/handle conflict/retry on failure
""",
)
topic(
    "Machine learning",
    """
How would you check whether a classifier generalizes?|held out data/test set/unseen examples|training data/train split/fit model|accuracy/precision/recall/F1
How would you evaluate a fraud model with rare positives?|class imbalance/rare cases/skewed distribution|precision/false positives|recall/false negatives
A model degrades after deployment. How would you detect and correct drift?|feature distribution/data drift/input shift|monitor performance/compare labels/track accuracy|retrain/rollback/refresh model
""",
)
topic(
    "Behavioral",
    """
Tell me about a team challenge and your contribution.|situation/team/project/challenge|I proposed/I built/I helped/I decided/I worked|result/outcome/improved/reduced/learned
Describe a disagreement at work. How did you resolve it?|conflict/disagreed/disagreement/different views|listened/discussed/compared/asked/feedback|agreed/resolved/compromise/outcome
How did you handle competing priorities under a tight deadline?|deadline/time limit/limited time|prioritized/trade off/delegated/ranked|delivered/impact/result/finished
""",
)
topic(
    "Project",
    """
In {project}, what problem were you trying to solve and what did you build?|problem/goal/needed/challenge|implemented/designed/built/developed|result/achieved/improved/learned
What design decision did you make in {project} and how did you validate it?|chose/selected/decision|because/trade off/alternative|measured/tested/validated/benchmark
What failure could affect {project}? Describe a recovery plan and how you would test it.|failure/outage/risk|recovery/fallback/retry/rollback|simulation/test/monitor/verify
""",
)
MODES = {
    "Technical": [
        "Python",
        "Networking",
        "Databases",
        "Machine learning",
        "Algorithms",
        "Linux",
        "Docker",
        "CI/CD",
        "Cybersecurity",
    ],
    "HR": ["Behavioral", "Project"],
    "Coding": ["Algorithms", "Python", "Databases"],
    "Cybersecurity": ["Cybersecurity", "Networking", "Linux"],
    "DevOps": ["CI/CD", "Docker", "Linux", "Networking"],
    "Resume": ["Project", "Behavioral"],
}
ALIASES = {
    "Networking": "tcp|dns|network|networking",
    "Cybersecurity": "cybersecurity|security|soc|phishing",
    "CI/CD": "git|ci/cd|jenkins|github actions|devops",
    "Docker": "docker|kubernetes|containers",
    "Machine learning": "ai|ml|machine learning|data scientist",
    "Databases": "sql|postgresql|databases|mysql|mongodb",
    "Algorithms": "algorithms|data structures|dsa|java|javascript|c[+][+]",
}


def skills(text):
    names = list(
        dict.fromkeys(q.topic for q in BANK if q.topic not in ("Project", "Behavioral"))
    )
    return [
        k
        for k in names
        if re.search(r"(?<!\w)(" + ALIASES.get(k, k) + r")(?!\w)", text, re.I)
    ]


def topics(cfg, profile):
    if "pool" in cfg:
        return cfg["pool"]
    pool = MODES[cfg["mode"]].copy()
    match = skills(cfg["role"] + " " + cfg["job"])
    known = profile.get("skills", [])
    if cfg["mode"] in ("Technical", "Resume"):
        pool = list(
            dict.fromkeys(
                (["Project"] if cfg["mode"] == "Resume" else []) + match + known + pool
            )
        )
    focus = cfg.get("topics", [])
    if focus:
        pool = [t for t in focus if t in pool]
    return sorted(
        pool,
        key=lambda t: (
            -(
                (t in known)
                + 2 * (t in match)
                + 4 * (t == "Project" and cfg["mode"] == "Resume")
            )
        ),
    )


@lru_cache
def generator():
    from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

    path = os.environ["QUESTION_MODEL"]
    return (
        AutoTokenizer.from_pretrained(path, local_files_only=True),
        AutoModelForSeq2SeqLM.from_pretrained(
            path, local_files_only=True, use_safetensors=True
        ),
    )


@lru_cache(maxsize=64)
def followup(prompt):
    tokenizer, model = generator()
    inputs = tokenizer(
        "Write one short interview follow-up question asking for an example. " + prompt,
        return_tensors="pt",
    )
    out = tokenizer.decode(
        model.generate(**inputs, max_new_tokens=36, do_sample=False)[0],
        skip_special_tokens=True,
    )
    return out if out.endswith("?") and out != prompt and len(out) < 200 else ""


def choose(cfg, profile, history):
    pool = topics(cfg, profile)
    used = [a["id"] for a in history]
    counts = {t: sum(BANK[i].topic == t for i in used) for t in pool}
    level = cfg["level"]
    if history and cfg["adaptive"]:
        last = history[-1]
        level = max(
            0,
            min(
                2, BANK[last["id"]].level + (last["score"] >= 75) - (last["score"] < 45)
            ),
        )
        if len(history) == 1 and level != BANK[last["id"]].level:
            counts[BANK[last["id"]].topic] -= 2
    options = [i for i, q in enumerate(BANK) if q.topic in pool and i not in used]
    best = min(
        options,
        key=lambda i: (
            counts[BANK[i].topic],
            pool.index(BANK[i].topic),
            abs(BANK[i].level - level),
        ),
    )
    q = BANK[best]
    project = next(iter(profile.get("projects", [])), "a recent project")
    prompt = q.prompt.format(project=project)
    if cfg["mode"] == "Resume" and q.topic not in ("Project", "Behavioral"):
        prompt += " Relate your answer to " + project + "."
    if os.getenv("QUESTION_MODEL") and q.topic != "Project":
        prompt += " " + followup(q.prompt)
    if q.topic == "Project" and profile.get("experience"):
        prompt += " Draw on your experience with " + profile["experience"][0] + "."
    if q.topic == "Behavioral":
        prompt += " Relate it to the " + cfg["role"] + " role."
    return dict(id=best, prompt=prompt, topic=q.topic, level=q.level)
