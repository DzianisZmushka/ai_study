from collections.abc import Callable


def variety(ask: Callable[..., str], prompt: str, temperatures: list[float], repeats: int = 8) -> dict[float, float]:
    """For each temperature return the share of different answers, from 0 to 1."""
    report = {}
    for temperature in temperatures:
        # A new seed for every repeat: a fixed one replays the same random choices.
        # The numbers 0..n-1 keep the whole experiment reproducible.
        answers = [ask(prompt, temperature=temperature, seed=seed) for seed in range(repeats)]
        report[temperature] = len(set(answers)) / repeats
    return report
