def split(cases: list[dict], per_label: int) -> tuple[list[dict], list[dict]]:
    groups: dict[str, list[dict]] = {}
    for case in cases:
        groups.setdefault(case["label"], []).append(case)
    for label, group in groups.items():
        if len(group) <= per_label:
            raise ValueError(f"{label}: {len(group)} cases, need at least {per_label + 1}")
    examples = [group[i] for i in range(per_label) for group in groups.values()]
    return examples, [case for case in cases if case not in examples]


def to_messages(system: str, examples: list[dict], text: str) -> list[dict]:
    messages = [{"role": "system", "content": system}]
    for example in examples:
        messages.append({"role": "user", "content": example["text"]})
        messages.append({"role": "assistant", "content": example["label"]})
    return messages + [{"role": "user", "content": text}]
