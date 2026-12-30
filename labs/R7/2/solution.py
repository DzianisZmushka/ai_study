import struct
from pathlib import Path

SIMPLE = {0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i", 6: "<f", 7: "<?", 10: "<Q", 11: "<q", 12: "<d"}
#        name     numbers in a block, bytes in a block
TYPES = {0: ("F32", 1, 4), 1: ("F16", 1, 2), 2: ("Q4_0", 32, 18), 8: ("Q8_0", 32, 34), 12: ("Q4_K", 256, 144),
         13: ("Q5_K", 256, 176), 14: ("Q6_K", 256, 210), 30: ("BF16", 1, 2)}


def one(f, code: str):
    return struct.unpack(code, f.read(struct.calcsize(code)))[0]


def value(f, kind: int):
    if kind == 8:
        return f.read(one(f, "<Q")).decode("utf-8", errors="replace")
    if kind == 9:
        inner, count = one(f, "<I"), one(f, "<Q")
        return [value(f, inner) for _ in range(count)]
    return one(f, SIMPLE[kind])


def size(shape: list[int], kind: int) -> int:
    _, numbers, volume = TYPES[kind]
    count = 1
    for n in shape:
        count *= n
    return count // numbers * volume


def read(path: str | Path) -> dict:
    with open(path, "rb") as f:
        if f.read(4) != b"GGUF":
            raise ValueError(f"{path} is not a GGUF file")
        version, tensors, pairs = one(f, "<I"), one(f, "<Q"), one(f, "<Q")
        if version not in (2, 3):
            raise ValueError(f"GGUF version {version} is not supported")
        meta = {}
        for _ in range(pairs):
            key = value(f, 8)
            meta[key] = value(f, one(f, "<I"))
        table = []
        for _ in range(tensors):
            name = value(f, 8)
            shape = [one(f, "<Q") for _ in range(one(f, "<I"))]
            kind, offset = one(f, "<I"), one(f, "<Q")
            table.append({"name": name, "shape": shape, "type": TYPES[kind][0], "bytes": size(shape, kind), "start": offset})
        step = meta.get("general.alignment", 32)
        data = -(-f.tell() // step) * step
        for tensor in table:
            tensor["start"] += data
    return {"version": version, "meta": meta, "tensors": table}
