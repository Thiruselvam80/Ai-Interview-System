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
# Append only. Saved interviews reference existing question indices.
topic(
    "Motivation",
    """
What drew you to this role, and what do you hope to learn?|personal interest/interested/enjoy/love/passion/drawn to/excited|role connection/role/team/opportunity/company/position|growth goal/learn/grow/improve/develop/build my
Tell me about work that left you feeling proud. Why did it matter to you?|specific situation/when/project/team/once/last|personal contribution/I helped/I led/I organized/I took/I worked/I created|meaning/proud/because/mattered/helped us/impact
If two job offers looked equally good on paper, how would you decide?|priorities/values/growth/culture/balance|compare options/compare/consider/weigh/ask|reasoning/because/so that/matters/important
""",
)
topic(
    "Teamwork",
    """
Think of a time you helped a teammate who was struggling. What did you notice, and what happened next?|team context/team/colleague/partner/classmate/friend|support/I helped/I asked/I offered/I listened/I shared/I explained/I showed/I stayed|effect/finished/completed/improved/together/confident/able to/learned
A teammate has a different opinion and the group is split. How would you help everyone move forward?|listen/listen/understand/hear/asked|common ground/shared goal/agree/common/compare/discuss|decision/decide/solution/next step/compromise/try
A new colleague is being left out of important conversations. How would you handle it?|private check in/check in/privately/ask/listen|inclusion/invite/include/share/introduce|follow up/follow up/check again/regular/feedback
""",
)
topic(
    "Communication",
    """
How would you explain a new idea to someone unfamiliar with your work?|audience/ask/understand/already know|plain language/simple/example/analogy/demonstrate|check understanding/questions/check/feedback/repeat
Tell me about a misunderstanding. How did you clear it up?|misunderstanding/confusion/misunderstood/unclear|clarify/clarified/asked/listened/talked|resolution/resolved/agreed/learned/confirmed
You have to tell a client their request will be delayed. What would you say and do next?|acknowledge/apologize/sorry/honest/acknowledge|new expectation/timeline/date/when/estimate|next step/update/alternative/follow up/option
""",
)
topic(
    "Growth",
    """
What's one skill you are working to improve, and how do you practice it?|specific skill/skill/speaking/communication/patience/time management/leadership|practice plan/practice/practise/every/weekly/course|progress measure/feedback/track/measure/improved/confidence
Tell me about a piece of feedback that was hard to hear. What did you change afterward?|feedback/feedback/manager/mentor/told|response/listened/asked/reflected/understood|change/changed/started/improved/now/learned
What would you do if a trusted mentor questioned a career decision you felt strongly about?|understand concerns/listen/ask/understand|reflect/consider/reflect/weigh/review|decision/decide/plan/reason/explain
""",
)
topic(
    "Ownership",
    """
Tell me about a mistake you made. How did you put it right?|own the mistake/mistake/missed/forgot/error/wrong|repair/apologized/informed/corrected/fixed/took responsibility|prevention/now/next time/learned/checklist/avoid
Two people need your help before the end of the day. How do you decide what to do first?|urgency/priority/urgent/deadline/impact|communicate/ask/tell/discuss/explain|plan/schedule/first/delegate/time
When did you take responsibility for something outside your usual duties? What was the outcome?|need/gap/problem/needed/challenge|initiative/volunteered/I took/I offered/I organized|outcome/result/improved/achieved/completed
""",
)
topic(
    "Adaptability",
    """
How do you settle into a new team in your first week?|connection/introduce/meet/talk/connect|learning/learn/observe/ask/listen|contribution/help/support/contribute/offer
Tell me about a time a plan changed at the last minute. How did you respond?|change/changed/unexpected/cancelled/suddenly|adjustment/adjusted/adapted/replanned/switched|outcome/finished/delivered/learned/result
Your team is anxious about a big change. How would you support them while handling your own uncertainty?|acknowledge/listen/feelings/concerns|clarity/ask/clarify/share/understand|support/check in/regular/support/together
""",
)
topic(
    "Java",
    """
What makes a Java String immutable? How would you build text repeatedly?|immutable/cannot modify/unchanged|new object/new string/new instance|StringBuilder/append
How do you decide between a List and a Set in Java?|duplicates/repeated values|order/index|unique/distinct
How would you safely close a file in Java if reading throws an exception?|try with resources/try block|AutoCloseable/closeable|automatic close/closed automatically/finally
""",
)
topic(
    "JavaScript",
    """
When would you choose const over let in JavaScript?|block scope/block scoped|reassign/reassignment|object mutation/change properties/modify object
How can a closure remember a value after its outer function returns?|inner function/nested function|outer scope/lexical environment|retains access/remembers/captured variable
How would you prevent a slow response from replacing a newer search result?|race condition/out of order|abort controller/AbortController/request id|latest response/ignore stale/check id
""",
)
topic(
    "C",
    """
What does a pointer store in C, and how would you use it safely?|memory address/address|dereference/indirection|check null/null pointer/valid address
How do you pass an array to a C function without reading past its end?|pointer/array decays|pass length/size parameter|bounds check/check index/limit
How do you safely resize a heap buffer in C?|realloc/allocate again|temporary pointer/temp pointer|check failure/check null/keep original
""",
)
SOFT = [
    "Motivation",
    "Teamwork",
    "Communication",
    "Growth",
    "Ownership",
    "Adaptability",
]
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
        "Java",
        "JavaScript",
        "C",
    ],
    "HR": SOFT,
    "Coding": ["Algorithms", "Python", "Java", "JavaScript", "C", "Databases"],
    "Cybersecurity": ["Cybersecurity", "Networking", "Linux"],
    "DevOps": ["CI/CD", "Docker", "Linux", "Networking"],
    "Resume": ["Project", "Behavioral"],
}
ALIASES = {
    "JavaScript": "javascript|typescript|react|node[.]js|js",
    "C": r"(?<![a-z])c(?![+#])",
    "Networking": "tcp|dns|network|networking",
    "Cybersecurity": "cybersecurity|security|soc|phishing",
    "CI/CD": "git|ci/cd|jenkins|github actions|devops",
    "Docker": "docker|kubernetes|containers",
    "Machine learning": "ai|ml|machine learning|data scientist",
    "Databases": "sql|postgresql|databases|mysql|mongodb",
    "Algorithms": "algorithms|data structures|dsa|c[+][+]",
}


def skills(text):
    names = list(dict.fromkeys(q.topic for q in BANK if q.topic in MODES["Technical"]))
    return [
        k
        for k in names
        if re.search(r"(?<!\w)(" + ALIASES.get(k, k) + r")(?!\w)", text, re.I)
    ]


def topics(cfg, profile):
    if "pool" in cfg:
        # Migrate unfinished HR interviews created with the old mixed question pool.
        if cfg["mode"] == "HR" and not set(cfg["pool"]) <= set(SOFT):
            return SOFT.copy()
        return cfg["pool"]
    pool = MODES[cfg["mode"]].copy()
    if cfg["mode"] == "HR":
        return [x for x in pool if not cfg.get("topics") or x in cfg["topics"]]
    match = skills(cfg["role"] + " " + cfg["job"])
    known = profile.get("skills", [])
    if cfg["mode"] in ("Technical", "Resume"):
        pool = list(
            dict.fromkeys(
                (["Project"] if cfg["mode"] == "Resume" else [])
                + match
                + [k for k in known if k in MODES["Technical"]]
                + pool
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
        if (
            cfg["mode"] != "HR"
            and len(history) == 1
            and level != BANK[last["id"]].level
        ):
            counts[BANK[last["id"]].topic] -= 2
    # Alternate HR openings across practice rounds. Keep role and CV matches
    # ahead of unrelated technical topics even after the first question.
    order = pool.copy()
    if cfg["mode"] == "HR":
        offset = cfg.get("opening", 0) % len(order)
        order = order[offset:] + order[:offset]
    if history and len(order) > 1:
        priority = set(cfg.get("priority", ()))
        offset = cfg.get("rotation", 0) % len(order)
        order = sorted(order[offset:] + order[:offset], key=lambda t: t not in priority)
    options = [i for i, q in enumerate(BANK) if q.topic in pool and i not in used]
    best = min(
        options,
        key=lambda i: (
            counts[BANK[i].topic],
            abs(BANK[i].level - level) if cfg["mode"] == "HR" else 0,
            order.index(BANK[i].topic),
            abs(BANK[i].level - level),
        ),
    )
    q = BANK[best]
    project = next(iter(profile.get("projects", [])), "a recent project")
    prompt = q.prompt.format(project=project)
    if cfg["mode"] == "Resume" and q.topic not in ("Project", "Behavioral"):
        prompt += " Relate your answer to " + project + "."
    if os.getenv("QUESTION_MODEL") and q.topic != "Project" and cfg["mode"] != "HR":
        prompt += " " + followup(q.prompt)
    if q.topic == "Project" and profile.get("experience"):
        prompt += " Draw on your experience with " + profile["experience"][0] + "."
    if q.topic == "Behavioral":
        prompt += " Relate it to the " + cfg["role"] + " role."
    if cfg["mode"] == "HR":
        prompt = prompt.replace("this role", "the " + cfg["role"] + " role")
    if not history:
        lead = (
            "Welcome! Let's talk about how you work with people."
            if cfg["mode"] == "HR"
            else "Take your time and walk me through your thinking."
        )
    elif history[-1]["topic"] == q.topic:
        lead = (
            "Let's go a little deeper."
            if q.level > history[-1]["level"]
            else "Let's try a different angle."
        )
    else:
        lead = (
            {
                "Motivation": "I'd like to hear what motivates you.",
                "Communication": "Let's turn to how you communicate.",
                "Teamwork": "Thanks for sharing. Now let's talk about your team.",
                "Growth": "I'm curious about how you've grown.",
                "Ownership": "Let's talk about taking responsibility.",
                "Adaptability": "I'd like to explore how you handle change.",
            }[q.topic]
            if cfg["mode"] == "HR"
            else "Next, let's look at " + q.topic + "."
        )
    return dict(id=best, prompt=prompt, topic=q.topic, level=q.level, lead=lead)
