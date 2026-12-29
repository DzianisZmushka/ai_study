def r(model, accuracy, seconds, size_gb):
    return {"model": model, "accuracy": accuracy, "seconds": seconds, "size_gb": size_gb}


RESULTS = [r("small", 0.75, 0.3, 1.0), r("medium", 0.92, 0.8, 2.7), r("medium-q4", 0.92, 0.6, 1.9), r("large", 1.0, 2.5, 3.4)]


def test_smallest_suitable_wins(task):
    assert task.choose(RESULTS, 0.9, 1.0) == "medium-q4"


def test_slow_model_is_rejected(task):
    assert task.choose(RESULTS, 0.7, 0.5) == "small"


def test_accuracy_requirement_can_need_the_large_one(task):
    assert task.choose(RESULTS, 0.95, 5) == "large"


def test_nothing_fits(task):
    assert task.choose(RESULTS, 0.95, 1.0) is None


def test_equal_size_prefers_accuracy(task):
    assert task.choose([r("a", 0.9, 1, 2), r("b", 0.95, 1, 2)], 0.8, 2) == "b"
