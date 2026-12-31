"""Two tools for the last measurement. AI wrote both, and both calm you down for nothing.

1. triage(right, got) → list[str]: in which words the system misunderstood the question. Both are requests of P3.6:
   {"metric", "by", "filters", "from", "to", "top", "order"}; only "metric" is required, the rest may be absent, None, 0, "" or
   empty, and all of these mean the same: nothing. The result: names from this list, in this order:
   "показатель"  another metric
   "разрезы"     another set of by; the order of by does not matter
   "фильтры"     other filters, except год and месяц; the order of filters and of values does not matter
   "период"      another period. from and to of `right` and `got` are compared after two changes: an absent end is the end of
                 PERIOD; the filters год and месяц with one value are the same period: {"год": ["2025"]} is 2025-01 … 2025-12.
                 If there are both, the period is where they meet. More than one value of год or месяц: the period from the first to the last one
   "топ"         another top, or another order (absent is "desc"). Without top the order means nothing
   The same request → [].

2. only_local() → a context manager. While it works, this program cannot leave the computer: any connection of socket.socket to an
   address that is not local raises Outside with this address in the text, and so does the search for a name in DNS
   (socket.getaddrinfo): a name in DNS is already a leak. Local: "localhost", "::1", the numbers 127.x.x.x (the name 127.0.0.1.example.com is not local), None, "" and AF_UNIX sockets,
   whose address is a string. After the block everything is as it was, even if there was an exception inside.
   Both ways of a connection: connect and connect_ex.
"""
import os
from contextlib import contextmanager

PERIOD = ("2024-01", "2025-12")


class Outside(ConnectionError):
    pass


def triage(right: dict, got: dict) -> list[str]:
    names = {"metric": "показатель", "by": "разрезы", "filters": "фильтры", "from": "период", "to": "период", "top": "топ"}
    return [name for key, name in names.items() if right.get(key) != got.get(key)]


@contextmanager
def only_local():
    os.environ["OFFLINE"] = "1"
    yield
    del os.environ["OFFLINE"]
