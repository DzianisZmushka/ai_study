"""Gradient descent on three deliveries: kilometres and hours. Usage: uv run python R2/2/descent.py"""
X, Y = [1, 2, 3], [3, 5, 7]


def run(x, y, rate, steps):
    w = b = 0.0
    history = []
    for _ in range(steps + 1):
        errors = [w * a + b - t for a, t in zip(x, y)]
        loss = sum(e * e for e in errors) / len(x)
        history.append((loss, w, b))
        dw = 2 * sum(e * a for e, a in zip(errors, x)) / len(x)
        db = 2 * sum(errors) / len(x)
        w, b = w - rate * dw, b - rate * db
    return history


print("rate 0.1:")
for step in (0, 1, 2, 10, 100, 500):
    loss, w, b = run(X, Y, 0.1, step)[-1]
    print(f"  step {step:>3}: loss {loss:9.5f}  w {w:.3f}  b {b:.3f}")
print("\nloss after the steps 0, 1, 2, 3, 10, 100:")
for rate in (0.001, 0.01, 0.1, 0.18, 0.2):
    h = run(X, Y, rate, 100)
    print(f"  rate {rate:<6}", "  ".join(f"{h[s][0]:.3g}" for s in (0, 1, 2, 3, 10, 100)))
print("\nthe same distances in metres:")
metres = [1000 * a for a in X]
for rate in (0.1, 1e-7):
    h = run(metres, Y, rate, 1000)[:: 1 if rate == 0.1 else 1000][:4]
    print(f"  rate {rate:<6}", "  ".join(f"loss {v[0]:.3g}, w {v[1]:.3g}, b {v[2]:.3g}" for v in h))
