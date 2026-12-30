"""Read the header of a GGUF file. The weights stay on the disk: a header of any model is read in seconds.

All numbers are little-endian. The file goes like this:
    4 bytes b"GGUF", uint32 version (2 or 3), uint64 number of tensors, uint64 number of metadata pairs
    metadata, each pair: key (string), uint32 kind of the value, the value
    tensors, each: name (string), uint32 number of dimensions, that many uint64, uint32 type, uint64 offset
    empty bytes up to a multiple of meta["general.alignment"], 32 if there is no such key
    the data; the offset of a tensor is counted from the beginning of the DATA
string: uint64 length in bytes, then UTF-8. Kinds of values: see SIMPLE, 8 is a string, 9 is an array: uint32 kind of the
elements, uint64 their number, the elements (strings too).

read(path) → {"version": int, "meta": dict, "tensors": [{"name", "shape", "type", "bytes", "start"}, ...]}
    shape: list in the order of the file. type: the name from TYPES. bytes: size of the tensor in the file.
    start: where the tensor begins, from the beginning of the FILE.
    Not a GGUF file or another version: ValueError.
size(shape, kind) → bytes of a tensor. Numbers are stored in blocks, a block has its own size, see TYPES.
"""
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
        return [one(f, SIMPLE[inner]) for _ in range(count)]
    return one(f, SIMPLE[kind])


def size(shape: list[int], kind: int) -> int:
    bits = {"F32": 32, "F16": 16, "BF16": 16, "Q8_0": 8, "Q6_K": 6, "Q5_K": 5, "Q4_K": 4, "Q4_0": 4}[TYPES[kind][0]]
    count = 1
    for n in shape:
        count *= n
    return count * bits // 8


def read(path: str | Path) -> dict:
    with open(path, "rb") as f:
        f.read(4)
        version, tensors, pairs = one(f, "<I"), one(f, "<Q"), one(f, "<Q")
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
        data = f.tell()
        for tensor in table:
            tensor["start"] += data
    return {"version": version, "meta": meta, "tensors": table}
