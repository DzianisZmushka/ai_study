"""An agent will rewrite the delivery price. Your checks are the only thing it will be tested with.

fee(weight_g, total, express=False) returns the price in whole rubles:
- weight_g is from 1 to 30000, total (the sum of the order) is from 0; anything else is ValueError;
- up to 1000 g inclusive 200, then +50 for every started kilogram above the first one;
- total from 5000 inclusive: delivery is free, but this does not work for express;
- express costs twice as much.

check(fee) calls the given function and fails (AssertionError or any other exception) if the function breaks the
contract. For a right function it returns nothing. It must not demand anything that is not written above.
Do not look into fee.py and do not test the text of the errors.
"""


def raises(fee, *args):
    """True if the call ends with ValueError."""
    try:
        fee(*args)
    except ValueError:
        return True
    return False


def check(fee):
    assert fee(500, 1000) == 200
    assert fee(2000, 1000) == 250
    assert fee(500, 6000) == 0
    assert fee(500, 1000, True) > 200
    assert isinstance(fee(2500, 100), int)
    assert raises(fee, -5, 100)
