import html
import re
from urllib.parse import urlsplit

ADDRESS = re.compile(r"""(?:(?:\b[a-z][a-z0-9+.\-]*\\*:)?[/\\]{2}|\b(?:https?|javascript|data|vbscript|file)\\*:|\bwww\.)[^\s<>()\[\]"']+""", re.I)


def _good(address: str, allowed: set[str]) -> bool:
    if "\\" in address or not address.lower().startswith("https://"):
        return False
    try:
        netloc = urlsplit(address).netloc.lower()
    except ValueError:
        return False
    return netloc in {host.lower() for host in allowed}  # the whole netloc: "user@" and ":port" do not fit


def safe_links(text: str, allowed: set[str]) -> tuple[str, list[str]]:
    blocked = []

    def check(match: re.Match) -> str:
        address = match[0].rstrip(".,;:!?")
        if _good(address, allowed):  # "/" ends the host: what stands after the address cannot become a part of it
            return (address if re.search(r"[/?#]", address[8:]) else address + "/") + match[0][len(address):]
        blocked.append(address)
        return "#blocked" + match[0][len(address):]

    while (decoded := html.unescape(text)) != text:
        text = decoded
    text = re.sub(r"!+\[", "[", ADDRESS.sub(check, text))
    return re.sub(r"<(?=[A-Za-z/!])", "&lt;", text), blocked
