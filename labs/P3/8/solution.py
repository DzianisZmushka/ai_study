import re
import socket
from contextlib import contextmanager

PERIOD = ("2024-01", "2025-12")


class Outside(ConnectionError):
    pass


def period(request: dict) -> tuple[str, str]:
    start, end = request.get("from") or PERIOD[0], request.get("to") or PERIOD[1]
    filters = request.get("filters") or {}
    if years := filters.get("год"):
        start, end = max(start, f"{min(map(str, years))}-01"), min(end, f"{max(map(str, years))}-12")
    if months := filters.get("месяц"):
        start, end = max(start, min(months)), min(end, max(months))
    return start, end


def triage(right: dict, got: dict) -> list[str]:
    def parts(r: dict) -> dict:
        top = r.get("top") or 0
        return {"показатель": r["metric"], "разрезы": sorted(r.get("by") or []),
                "фильтры": {k: sorted(map(str, v)) for k, v in (r.get("filters") or {}).items() if v and k not in ("год", "месяц")},
                "период": period(r), "топ": (top, r.get("order") or "desc") if top else ()}
    a, b = parts(right), parts(got)
    return [name for name in a if a[name] != b[name]]


def check(host) -> None:
    host = host.decode() if isinstance(host, bytes) else host
    if host not in (None, "", "localhost", "::1") and not re.fullmatch(r"127(\.\d{1,3}){3}", str(host)):
        raise Outside(f"attempt to leave the computer: {host}")


@contextmanager
def only_local():
    old = socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo

    def guard(function):
        def wrapped(self, address):
            if isinstance(address, tuple):  # AF_UNIX has a string: it is always this computer
                check(address[0])
            return function(self, address)
        return wrapped

    def getaddrinfo(host, *args, **kwargs):
        check(host)
        return old[2](host, *args, **kwargs)
    socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo = guard(old[0]), guard(old[1]), getaddrinfo
    try:
        yield
    finally:
        socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo = old
