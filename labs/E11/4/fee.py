"""The right code. Do not change it: your checks are the task."""


def fee(weight_g: int, total: int, express: bool = False) -> int:
    if weight_g < 1 or weight_g > 30000:
        raise ValueError("weight is out of range")
    if total < 0:
        raise ValueError("total is negative")
    if total >= 5000 and not express:
        return 0
    price = 200
    if weight_g > 1000:
        price += (weight_g - 1000 + 999) // 1000 * 50
    if express:
        price = price * 2
    return price
