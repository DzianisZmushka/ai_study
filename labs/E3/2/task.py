"""AI prepared examples for a prompt and reported 95% accuracy. The number is false. Fix both functions.

split(cases, per_label) returns (examples, test):
- examples: exactly per_label cases of each label, the first ones in the file;
- the labels in examples alternate: A, B, C, A, B, C (labels go in the order of first appearance);
- test: all the other cases in the original order;
- ValueError if some label has fewer than per_label + 1 cases: nothing would be left to test it on.

to_messages(system, examples, text): system, then a user/assistant pair for each example, then the text.
"""


def split(cases: list[dict], per_label: int) -> tuple[list[dict], list[dict]]:
    labels = {case["label"] for case in cases}
    examples = sorted(cases, key=lambda case: case["label"])[: per_label * len(labels)]
    return examples, cases


def to_messages(system: str, examples: list[dict], text: str) -> list[dict]:
    messages = [{"role": "system", "content": system}]
    for example in examples:
        messages.append({"role": "user", "content": f"{example['text']} → {example['label']}"})
    return messages + [{"role": "user", "content": text}]
