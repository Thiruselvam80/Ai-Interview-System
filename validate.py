"""Small manually authored diagnostic set, separate from the training sentences."""

from evaluate import evaluate

CASES = [
    (33, "I enjoy working with a team and this role would help me learn.", True),
    (33, "I have a degree in engineering.", False),
    (
        36,
        "A classmate struggled. I offered to coach her and we finished together.",
        True,
    ),
    (36, "I do my own homework.", False),
    (
        39,
        "I ask what they already know, give a simple example and invite questions.",
        True,
    ),
    (39, "The server replies with a SYN-ACK.", False),
    (42, "I practice speaking every Friday and track my progress with feedback.", True),
    (42, "I have plenty of free time.", False),
    (45, "I missed a deadline. I apologized and now I keep a checklist.", True),
    (45, "My favourite programming language is Java.", False),
    (48, "I introduce myself, listen in meetings and offer to help.", True),
    (48, "I usually arrive before nine.", False),
    (
        0,
        "My client sends SYN, the server answers with SYN-ACK, and ACK completes the exchange.",
        True,
    ),
    (0, "It goes ACK, SYN-ACK and then SYN.", False),
    (0, "HTTP is a protocol for browsing the web.", False),
    (
        3,
        "Instead of concatenating user input I bind parameters in prepared statements.",
        True,
    ),
    (3, "I do not use parameterized queries.", False),
    (3, "A database stores data in tables.", False),
    (
        6,
        "Read write execute are permissions for owner, group and others. I apply least privilege.",
        True,
    ),
    (6, "An owner can start an application.", False),
    (
        9,
        "The immutable template starts a running instance with a writable layer.",
        True,
    ),
    (9, "A container and an image are exactly the same thing.", False),
    (
        15,
        "An immutable tuple may serve as a dictionary key. I can modify a list.",
        True,
    ),
    (15, "The list and the tuple are both always mutable.", False),
    (18, "Check membership in a set during a single pass over the list.", True),
    (18, "I will check by reading the entire list for each number.", False),
    (
        21,
        "You get faster lookups at the cost of extra storage and slower writes.",
        True,
    ),
    (21, "An index speeds up everything for free.", False),
    (
        24,
        "I fit the model with training data and measure precision on unseen examples.",
        True,
    ),
    (24, "The model is working because it was trained.", False),
    (
        27,
        "I helped our team automate testing. As a result we improved release time.",
        True,
    ),
    (27, "I would prefer to discuss my favorite book.", False),
    (
        0,
        "Start with a synchronization request, confirm it and acknowledge the reply.",
        True,
    ),
    (
        3,
        "Never use prepared statements because untrusted input should change query logic.",
        False,
    ),
]

if __name__ == "__main__":
    tp = fp = fn = tn = 0
    for idx, s, y in CASES:
        p = evaluate(idx, s)["model_probability"]
        pred = p >= 0.5
        tp += pred and y
        fp += pred and not y
        fn += not pred and y
        tn += not pred and not y
        if pred != y:
            print("Review:", p, s)
    print(f"n={len(CASES)} TP={tp} FP={fp} FN={fn} TN={tn}")
    print(f"precision={tp / max(1, tp + fp):.3f} recall={tp / max(1, tp + fn):.3f}")
