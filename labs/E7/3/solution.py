import re


def _pieces(lines: list[str], limit: int) -> list[str]:
    result, now, header = [], [], []
    for i, line in enumerate(lines):
        if not line.startswith("|"):
            header = []
        elif not header:
            header = lines[i:i + 2]
        if now and len("\n".join([*now, line])) > limit:
            result.append("\n".join(now))
            # a cut inside the rows of a table: the header goes to the next piece too
            now = list(header) if header and line not in header else []
        now.append(line)
    return result + ["\n".join(now)] if now else result


def chunk(title: str, text: str, limit: int) -> list[str]:
    result, path, body = [], {}, []

    def close():
        names = [name for _, name in sorted(path.items()) if name != title]
        result.extend(" > ".join([title, *names]) + "\n" + piece for piece in _pieces(body, limit))
        body.clear()

    for line in text.splitlines():
        heading = re.match(r"(#{1,3}) (.+)", line)
        if heading:
            close()
            level = len(heading[1])
            path = {k: v for k, v in path.items() if k < level} | {level: heading[2].strip()}
        elif line.strip():
            body.append(line)
    close()
    return result
