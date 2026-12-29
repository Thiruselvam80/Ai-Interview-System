"""A bounded expression simulator for four introductory language courses."""

import ast
import re
import operator as op
from dataclasses import dataclass


@dataclass(frozen=True)
class Lesson:
    title: str
    body: str
    example: str
    walkthrough: str
    quiz: list
    task: str
    template: str
    solution: str
    cases: list


def lesson(
    title, body, example, trace, q1, q2, task, template, solution, inputs, outputs
):
    questions = []
    for row in (q1, q2):
        prompt, answer, b, c, why = row.split("|")
        questions.append(
            dict(
                question=prompt, options=[answer, b, c], answer=answer, explanation=why
            )
        )
    assert len(inputs) == len(outputs)
    return Lesson(
        title,
        body,
        example,
        trace,
        questions,
        task,
        template,
        solution,
        list(zip(inputs, outputs)),
    )


TRACKS = {
    "python": [
        lesson(
            "Prices and arithmetic",
            "Python binds a name to a value when you use =. Use descriptive names so a formula reads like a sentence. Multiplication happens before addition. Two asterisks raise a value to a power, so 3 ** 2 gives 9. Put a calculation in parentheses to do it first.",
            "price = 12\ncount = 3\nfee = 2\nprint(price * count + fee)",
            "Python multiplies 12 by 3, then adds the single delivery fee. The printed total is 38. Adding the fee before multiplying would charge it three times.",
            "What does 2 + 3 * 4 produce?|14|20|24|Multiplication is evaluated first.",
            "Which operator raises a number to a power in Python?|**|^|//|Two asterisks mean exponentiation.",
            "Return the cost of qty items at price each, plus a single fee of 5.",
            "def total(price, qty):\n    return ___",
            "price * qty + 5",
            [dict(price=4, qty=2), dict(price=7, qty=0), dict(price=12, qty=3)],
            [13, 5, 41],
        ),
        lesson(
            "Index a list",
            "A list holds ordered values. The first item has index 0. In Python, -1 counts back from the end, so it finds the last item even if the list grows. An empty list has no last item.",
            "temperatures = [21, 25, 19]\nprint(temperatures[0])\nprint(temperatures[-1])",
            "The first lookup prints 21. The second prints 19. For the change in temperature subtract the first reading from the last, preserving the sign.",
            "Which literal makes a list?|[4, 7]|(4, 7)|{4, 7}|Square brackets create a list.",
            "What does [8, 6, 4][-1] return?|4|8|6|Negative one selects the last element.",
            "Return the final reading minus the first. The readings list is never empty.",
            "def change(readings):\n    return ___",
            "readings[-1] - readings[0]",
            [dict(readings=[5, 6, 9]), dict(readings=[8, 2]), dict(readings=[4])],
            [4, -6, 0],
        ),
        lesson(
            "Text and string methods",
            "Strings are immutable. Calling a method like strip() returns new text without the surrounding whitespace. You can call lower() on that result to normalize the case for a comparison.",
            "label = '  Blue  '\nclean = label.strip().lower()\nprint(clean)",
            "strip() produces 'Blue'. lower() then produces 'blue'. The original label still has both spaces and its capital letter.",
            "Which expression removes surrounding whitespace?|name.strip()|name.trim()|name.clean()|Python strings use strip().",
            "After s.upper() alone, what happens to s?|It stays unchanged|It is overwritten|It becomes empty|Store the returned string to keep the change.",
            "Normalize a username by removing outside spaces and converting it to lowercase.",
            "def normalize(name):\n    return ___",
            "name.strip().lower()",
            [dict(name="  ADA "), dict(name="Kim Lee"), dict(name="  ")],
            ["ada", "kim lee", ""],
        ),
        lesson(
            "Return a decision",
            "A function returns a value to its caller. A comparison such as total >= 10 produces a Boolean. Use and to require two conditions to hold at the same time.",
            "def valid(n):\n    return n >= 1 and n <= 9\n\nprint(valid(9))",
            "The bounds include both endpoints. For 9 both comparisons are true. Passing 10 would fail the second comparison.",
            "Which keyword creates a function?|def|func|function|Python starts a function definition with def.",
            "Which operator requires both tests to pass?|and|or|not|and checks both conditions.",
            "Return True when score is between 50 and 100 inclusive. Check both bounds.",
            "def passes(score):\n    return ___",
            "score >= 50 and score <= 100",
            [dict(score=n) for n in (49, 50, 100, 101)],
            [False, True, True, False],
        ),
    ],
    "java": [
        lesson(
            "Integer math in Java",
            "An int holds a whole number. An integer division drops the fractional part. Use % to get the remainder, which is useful when packing items into boxes or converting minutes.",
            "int minutes = 135;\nint hours = minutes / 60;\nint extra = minutes % 60;",
            "Two full hours use 120 minutes. hours is 2 and extra is 15. Dividing by zero is invalid.",
            "What is 17 / 5 using int operands?|3|3.4|4|The fractional part is discarded.",
            "Which operator gives the remainder?|%|/|*|The remainder is left after complete groups.",
            "Return the number of loose eggs after filling boxes of 6.",
            "static int loose(int eggs) {\n    return ___;\n}",
            "eggs % 6",
            [dict(eggs=n) for n in (14, 12, 5)],
            [2, 0, 5],
        ),
        lesson(
            "Compare String values",
            "A Java String is an object. Use equals() to compare text. The == operator checks whether two references point to the same object. Use equalsIgnoreCase() to compare text when capitalization should not matter.",
            'String left = "Green";\nString right = "green";\nboolean same = left.equalsIgnoreCase(right);',
            "same becomes true although the first letters have different cases. Both references must be non-null for the examples in this lesson.",
            "Which compares text exactly?|a.equals(b)|a == b|a = b|equals compares the contents.",
            "Which ignores case?|equalsIgnoreCase|toString|length|equalsIgnoreCase permits a case difference.",
            "Return true for matching ASCII labels regardless of capitalization.",
            "static boolean matches(String a, String b) {\n    return ___;\n}",
            "a.equalsIgnoreCase(b)",
            [dict(a="Gold", b="gold"), dict(a="A", b="B"), dict(a="", b="")],
            [True, False, True],
        ),
        lesson(
            "Navigate an array",
            "An int[] has a fixed number of elements. Use the length field without parentheses to get its size. Valid indices range from zero to length minus one.",
            "int[] marks = {6, 9, 7};\nint end = marks.length - 1;\nSystem.out.println(marks[end]);",
            "The array holds three elements. The last index is 2, which gives 7. An index equal to the length would be out of bounds.",
            "How do you find array size?|a.length|a.length()|a.size()|Java arrays expose the length field.",
            "What is the last index of a four-element array?|3|4|1|Indices begin at zero.",
            "Return the last integer in a nonempty Java array.",
            "static int last(int[] nums) {\n    return ___;\n}",
            "nums[nums.length - 1]",
            [dict(nums=[2, 4, 7]), dict(nums=[9]), dict(nums=[-3, 0])],
            [7, 9, 0],
        ),
        lesson(
            "Design a Boolean method",
            "A method signature names the operation and declares each parameter type. A boolean result is true or false. Use && to require both conditions. Unlike an array, a String uses the length() method.",
            "static boolean shortTag(String tag) {\n    return tag.length() > 0 && tag.length() <= 5;\n}",
            "A tag of length 5 passes. An empty string fails immediately and Java skips the second check. This is called short-circuit evaluation.",
            "Which type holds true or false?|boolean|int|String|Java uses the primitive type boolean.",
            "How do you count a String's characters here?|s.length()|s.length|len(s)|String exposes a method.",
            "Accept a non-null ASCII name with 3 to 8 characters inclusive.",
            "static boolean valid(String name) {\n    return ___;\n}",
            "name.length() >= 3 && name.length() <= 8",
            [dict(name=n) for n in ("ab", "Sam", "abcdefgh", "morechars")],
            [False, True, True, False],
        ),
    ],
    "javascript": [
        lesson(
            "Calculate a cart total",
            "Use const for a binding you will not reassign and let for a value you will update. Use numeric inputs for arithmetic. Applying + to a number and a string can concatenate them instead.",
            "const cost = 8;\nlet units = 2;\nunits = units + 1;\nconsole.log(cost * units);",
            "units changes from 2 to 3. cost stays 8. Multiplying the two numbers prints 24.",
            "Which declaration allows reassignment?|let|const|static|let allows reassignment in the current block.",
            "What does 4 + '2' produce?|'42'|6|8|A string operand can turn + into concatenation.",
            "Return the total for units items after subtracting a single discount of 3.",
            "function total(cost, units) {\n  return ___;\n}",
            "cost * units - 3",
            [dict(cost=4, units=2), dict(cost=7, units=1), dict(cost=3, units=1)],
            [5, 4, 0],
        ),
        lesson(
            "Compare without coercion",
            "Use === when comparing values so the types must also match. The result is a Boolean. Use !== for strict inequality. Keeping types explicit prevents an empty string or zero from being mistaken for a flag.",
            "const entered = '5';\nconsole.log(entered === 5);\nconsole.log(entered === '5');",
            "The first comparison prints false because the types differ. The second prints true because both operands are identical strings.",
            "Which operator compares type and value?|===|=|==|Triple equals uses strict equality.",
            "Is 0 === false true or false?|false|true|undefined|A number and a Boolean have different types.",
            "Return true when a and b have equal primitive values and types. Use strict comparison.",
            "const same = (a, b) => ___;",
            "a === b",
            [
                dict(a=3, b="3"),
                dict(a="hi", b="hi"),
                dict(a=0, b=False),
                dict(a=3, b=3),
            ],
            [False, True, False, True],
        ),
        lesson(
            "Read array elements",
            "Arrays start at index zero. The length property updates when the array grows. Access the final element by subtracting one from length, or use at(-1) to count backward.",
            "const queue = ['A', 'B'];\nqueue.push('C');\nconsole.log(queue.at(-1));",
            "The array grows to three entries and the last one is C. A const binding still allows the contents of an array to change.",
            "Which property counts array slots?|length|size|count|Use the length property.",
            "What does items.at(-1) select?|Last element|First element|Array length|Negative positions count from the end.",
            "Return the last entry of a nonempty queue.",
            "const latest = queue => ___;",
            "queue.at(-1)",
            [dict(queue=["X", "Y"]), dict(queue=["A"]), dict(queue=[3, 4, 6])],
            ["Y", "A", 6],
        ),
        lesson(
            "Chain string operations",
            "The arrow after a parameter defines a function. With a single expression it returns the result directly. trim() removes extra outside spaces and toUpperCase() changes the case of the remaining characters.",
            "const clean = city => city.trim().toLowerCase();\nconsole.log(clean('  DELHI '));",
            "trim() produces DELHI. The second method produces delhi. Internal spaces between words are preserved.",
            "Which method removes outside spaces?|trim()|strip()|cut()|JavaScript strings implement trim().",
            "Which doubles a number with an arrow function?|x => x * 2|x -> x * 2|x = x + 2|A single expression after => is returned.",
            "Trim the label and return uppercase text.",
            "const badge = label => ___;",
            "label.trim().toUpperCase()",
            [dict(label="  ab "), dict(label="New York"), dict(label="")],
            ["AB", "NEW YORK", ""],
        ),
    ],
    "c": [
        lesson(
            "Work with whole numbers",
            "In C, int stores a whole number. Dividing two positive integers discards the remainder. Use / for full groups and % for what is left over.",
            "int count = 17;\nint trays = count / 5;\nint left = count % 5;",
            "Three full trays hold 15 items. The remaining two are left over. Both variables have type int.",
            "Which type holds a whole number?|int|float|void|An int represents a signed integer.",
            "What is 16 / 3 with int operands?|5|5.33|6|Integer division truncates towards zero.",
            "Return how many complete teams of four fit in a nonnegative player count.",
            "int teams(int players) {\n    return ___;\n}",
            "players / 4",
            [dict(players=n) for n in (11, 3, 16)],
            [2, 0, 4],
        ),
        lesson(
            "Combine conditions",
            "A C comparison yields 1 when true and 0 when false. Use && to require both conditions. The remainder operator helps identify numbers divisible by a fixed integer.",
            "int positive_even(int n) {\n    return n > 0 && n % 2 == 0;\n}",
            "The positivity test rejects zero. With 8 the remainder is zero and both tests pass, so the function returns 1.",
            "Which operator means logical AND?|&&|&|and|Double ampersand combines conditions.",
            "Which comparison checks equality?|==|=|===|A single equals sign assigns.",
            "Return 1 if n is positive and divisible by 3, otherwise 0.",
            "int valid(int n) {\n    return ___;\n}",
            "n > 0 && n % 3 == 0",
            [dict(n=n) for n in (9, 5, 0, -3)],
            [1, 0, 0, 0],
        ),
        lesson(
            "Pass an array with its size",
            "A function parameter declared int a[] receives a pointer to the first element. Pass the element count separately because the function cannot recover it from that pointer. Valid positions end at n minus one.",
            "int first(int a[], int n) {\n    return a[0];  /* requires n > 0 */\n}",
            "With {7, 9, 2}, the first element is 7. n is 3 and the last element is a[2]. Access outside the array has undefined behavior.",
            "Which position holds the first element?|0|1|n|C arrays start at zero.",
            "Why pass n separately?|The pointer lacks the count|It allocates memory|The array starts at n|An array parameter decays to a pointer.",
            "Return the last integer of array a. The caller guarantees n is positive.",
            "int last(int a[], int n) {\n    return ___;\n}",
            "a[n - 1]",
            [dict(a=[4, 7, 3], n=3), dict(a=[11], n=1), dict(a=[5, -1], n=2)],
            [3, 11, -1],
        ),
        lesson(
            "Measure a C string",
            "A C string is an array of characters ending in a zero byte. Include <string.h> for strlen. The length excludes the terminator. A copy needs one extra byte to hold it.",
            '#include <string.h>\nsize_t used = strlen("cat");',
            "The letters c, a and t occupy three bytes. strlen returns 3. The original literal takes four bytes including the final zero.",
            "Where is strlen declared?|<string.h>|<stdio.h>|<math.h>|Use the string handling header.",
            "Does strlen count the terminating zero?|No|Yes|Only for empty strings|The count stops before the terminator.",
            "Return the number of bytes required to copy the complete ASCII string including its terminator.",
            "#include <string.h>\nsize_t space(const char *s) {\n    return ___;\n}",
            "strlen(s) + 1",
            [dict(s=s) for s in ("abc", "", "hello world")],
            [4, 1, 12],
        ),
    ],
}


def check_code(lang, lesson, code):
    """Interpret only the expression subset taught here. Never execute learner code."""
    code = code.strip()
    if (
        not code
        or len(code) > 200
        or not re.fullmatch(r"[A-Za-z0-9_+\-*/%(). \t\[\]<>=!&]+", code)
    ):
        raise ValueError(
            "Enter just the expression for the blank, without a semicolon."
        )
    if lang != "python":
        if re.search(r"\b(and|or|not|True|False)\b|//", code):
            raise ValueError("Use operators from the selected language.")
        code = code.replace("&&", " and ")
    if lang == "javascript":
        if re.search(r"(?<![=!])==(?!=)|!=(?!=)", code):
            raise ValueError("Use === or !== for a strict comparison.")
        code = code.replace("===", "==").replace("!==", "!=")
    try:
        root = ast.parse(code, mode="eval").body
    except (SyntaxError, RecursionError):
        raise ValueError(
            "Check the expression syntax, brackets and operators."
        ) from None
    if len(list(ast.walk(root))) > 48:
        raise ValueError("Try a shorter expression.")

    def integer(v):
        if type(v) is not int or abs(v) > 10**8:
            raise ValueError("Use small integers here.")
        return v

    def calc(node, env):
        def value(n):
            return calc(n, env)

        if isinstance(node, ast.Name) and node.id in env:
            return env[node.id]
        if isinstance(node, ast.Constant):
            return integer(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -integer(value(node.operand))
        if isinstance(node, ast.BinOp):
            a, b = integer(value(node.left)), integer(value(node.right))
            if isinstance(node.op, ast.Div) and lang in ("c", "java"):
                return int(a / b)
            if isinstance(node.op, ast.FloorDiv) and lang == "python":
                return a // b
            if isinstance(node.op, ast.Mod):
                return a % b if lang == "python" else a - int(a / b) * b
            fn = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul}.get(type(node.op))
            if fn:
                return integer(fn(a, b))
        if isinstance(node, ast.Subscript):
            seq, i = value(node.value), integer(value(node.slice))
            if not isinstance(seq, list) or (i < 0 and lang != "python"):
                raise ValueError("Check the array index.")
            return seq[i]
        if isinstance(node, ast.Attribute) and node.attr == "length":
            seq = value(node.value)
            if lang in ("java", "javascript") and isinstance(seq, list):
                return len(seq)
        if isinstance(node, ast.Call) and not node.keywords:
            args = [value(x) for x in node.args]
            if isinstance(node.func, ast.Name) and len(args) == 1:
                if (lang, node.func.id) in (("python", "len"), ("c", "strlen")):
                    return len(args[0])
            if isinstance(node.func, ast.Attribute):
                s = value(node.func.value)
                m = node.func.attr
                if (
                    lang == "javascript"
                    and m == "at"
                    and len(args) == 1
                    and isinstance(s, list)
                ):
                    return s[integer(args[0])]
                if isinstance(s, str):
                    if (
                        lang == "java"
                        and m in ("equals", "equalsIgnoreCase")
                        and len(args) == 1
                        and isinstance(args[0], str)
                    ):
                        return (
                            s.lower() == args[0].lower()
                            if m == "equalsIgnoreCase"
                            else s == args[0]
                        )
                    fn = {
                        ("python", "strip"): str.strip,
                        ("python", "lower"): str.lower,
                        ("python", "upper"): str.upper,
                        ("javascript", "trim"): str.strip,
                        ("javascript", "toLowerCase"): str.lower,
                        ("javascript", "toUpperCase"): str.upper,
                        ("java", "length"): len,
                    }.get((lang, m))
                    if fn and not args:
                        return fn(s)
        if isinstance(node, ast.Compare) and (len(node.ops) == 1 or lang == "python"):
            a = value(node.left)
            for token, bnode in zip(node.ops, node.comparators):
                b = value(bnode)
                fn = {
                    ast.Lt: op.lt,
                    ast.Gt: op.gt,
                    ast.LtE: op.le,
                    ast.GtE: op.ge,
                    ast.Eq: op.eq,
                    ast.NotEq: op.ne,
                }.get(type(token))
                if not fn:
                    raise ValueError("Use a comparison operator.")
                if lang == "javascript" and type(a) is not type(b):
                    result = isinstance(token, ast.NotEq)
                else:
                    result = fn(a, b)
                if not result:
                    return False
                a = b
            return True
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And):
            return all(value(x) for x in node.values)
        raise ValueError(
            "Check the names and operators. Use the syntax from this lesson."
        )

    cases = []
    for env, expected in lesson.cases:
        try:
            actual = calc(root, env)
            if lang == "c" and isinstance(actual, bool):
                actual = int(actual)
            passed = actual == expected and type(actual) is type(expected)
        except (IndexError, ZeroDivisionError, TypeError):
            actual, passed = "Invalid index, type or division", False
        cases.append(dict(inputs=env, expected=expected, actual=actual, passed=passed))
    return cases
