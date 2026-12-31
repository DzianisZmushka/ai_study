import socket

import pytest

Y = {"from": "2025-01", "to": "2025-12"}


@pytest.mark.parametrize("right, got", [
    ({"metric": "выручка"}, {"metric": "выручка", "by": [], "filters": {}, "from": "", "to": None, "top": 0, "order": "asc"}),
    ({"metric": "выручка", "by": ["филиал", "месяц"]}, {"metric": "выручка", "by": ["месяц", "филиал"]}),
    ({"metric": "выручка", **Y}, {"metric": "выручка", "filters": {"год": ["2025"]}}), ({"metric": "выручка", **Y}, {"metric": "выручка", "from": "2025-01"}),
    ({"metric": "выручка", "from": "2025-03", "to": "2025-03"}, {"metric": "выручка", "filters": {"месяц": ["2025-03"]}, **Y}),
    ({"metric": "выручка", "filters": {"филиал": ["Невский", "Озерки"]}}, {"metric": "выручка", "filters": {"филиал": ["Озерки", "Невский"]}}),
    ({"metric": "выручка", "by": ["год"]}, {"metric": "выручка", "by": ["год"], "filters": {"год": ["2024", "2025"]}}),
    ({"metric": "выручка", "by": ["врач"], "top": 3}, {"metric": "выручка", "by": ["врач"], "top": 3, "order": "desc"})])
def test_the_same_meaning(task, right, got):
    assert task.triage(right, got) == [], "Смысл один, записано по-разному"


@pytest.mark.parametrize("right, got, parts", [
    ({"metric": "выручка", **Y}, {"metric": "оплаты", **Y}, ["показатель"]), ({"metric": "выручка", **Y}, {"metric": "выручка"}, ["период"]),
    ({"metric": "выручка", "by": ["врач"], "top": 1, "order": "asc"}, {"metric": "выручка", "by": ["врач"], "top": 1}, ["топ"]),
    ({"metric": "выручка", "filters": {"город": ["Екатеринбург"]}}, {"metric": "неявки", "by": ["город"]}, ["показатель", "разрезы", "фильтры"]),
    ({"metric": "выручка", **Y}, {"metric": "выручка", "from": "2025-02", "to": "2025-11", "top": 5}, ["период", "топ"])])
def test_differences(task, right, got, parts):
    assert task.triage(right, got) == parts


@pytest.fixture
def server():
    s = socket.create_server(("127.0.0.1", 0))
    yield s.getsockname()[1]
    s.close()


def test_local_works(task, server):
    with task.only_local():
        for host in ("127.0.0.1", "localhost"):
            socket.create_connection((host, server), timeout=3).close()


# 192.0.2.1 is reserved for documentation: nobody answers there
@pytest.mark.parametrize("method", ["connect", "connect_ex"])
def test_outside_is_closed(task, method):
    s = socket.socket()
    s.settimeout(0.2)
    with task.only_local(), pytest.raises(task.Outside, match="192.0.2.1"):
        getattr(s, method)(("192.0.2.1", 80))
    s.close()


@pytest.mark.parametrize("name", ["example.com", "127.0.0.1.example.com"])
def test_names_are_not_asked(task, name):
    with task.only_local(), pytest.raises(task.Outside, match=name):
        socket.getaddrinfo(name, 443)


def test_everything_is_back(task):
    before = socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo
    with pytest.raises(ZeroDivisionError):
        with task.only_local():
            1 / 0
    assert (socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo) == before
