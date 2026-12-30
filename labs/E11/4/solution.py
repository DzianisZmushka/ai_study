def raises(fee, *args):
    try:
        fee(*args)
    except ValueError:
        return True
    return False


def check(fee):
    # both sides of every border
    assert fee(1, 0) == 200 and fee(1000, 0) == 200
    assert fee(1001, 0) == 250 and fee(2000, 0) == 250
    assert fee(2001, 0) == 300 and fee(30000, 0) == 200 + 29 * 50
    assert fee(500, 4999) == 200 and fee(500, 5000) == 0
    # the rules meet each other
    assert fee(500, 0, True) == 400 and fee(2500, 0, True) == 600
    assert fee(500, 5000, True) == 400
    # forbidden values, also when delivery is free or express
    for weight, total in ((0, 0), (30001, 0), (30001, 5000), (500, -1)):
        assert raises(fee, weight, total) and raises(fee, weight, total, True)
