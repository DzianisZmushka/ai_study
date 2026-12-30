import struct

import pytest


def text(s):
    raw = s.encode()
    return struct.pack("<Q", len(raw)) + raw


def build(path, pairs, tensors, align=32, magic=b"GGUF", version=3):
    """A small real GGUF. pairs: (key, kind, bytes of the value); tensors: (name, shape, type, data)."""
    head = magic + struct.pack("<IQQ", version, len(tensors), len(pairs))
    head += b"".join(text(k) + struct.pack("<I", kind) + raw for k, kind, raw in pairs)
    data = b""
    for name, shape, kind, raw in tensors:
        head += text(name) + struct.pack(f"<I{len(shape)}QIQ", len(shape), *shape, kind, len(data))
        data += raw + b"\0" * (-len(raw) % align)
    path.write_bytes(head + b"\0" * (-len(head) % align) + data)
    return path


F32 = struct.pack("<4f", 1, 2, 3, 4)


def test_meta(task, tmp_path):
    words = struct.pack("<IQ", 8, 2) + text("да") + text("hello")
    file = build(tmp_path / "a", [("general.name", 8, text("Модель")), ("x.block_count", 4, struct.pack("<I", 24)),
                                  ("tokens", 9, words), ("flags", 9, struct.pack("<IQ3?", 7, 3, True, False, True))], [])
    found = task.read(file)
    assert found["version"] == 3 and found["tensors"] == []
    assert found["meta"] == {"general.name": "Модель", "x.block_count": 24, "tokens": ["да", "hello"], "flags": [True, False, True]}


def test_tensor_is_where_it_starts(task, tmp_path):
    file = build(tmp_path / "a", [("k", 8, text("odd length"))], [("w", [4], 0, F32), ("v", [2, 2], 0, F32[::-1])])
    for tensor, raw in zip(task.read(file)["tensors"], (F32, F32[::-1])):
        assert file.read_bytes()[tensor["start"] :][: tensor["bytes"]] == raw, "Начало данных не там: заголовок дополняют до границы"


def test_any_length_of_the_header(task, tmp_path):
    for extra in range(32):  # one of these headers ends exactly on the border: nothing to skip there
        file = build(tmp_path / "a", [("k", 8, text("x" * extra))], [("w", [4], 0, F32)])
        tensor = task.read(file)["tensors"][0]
        assert file.read_bytes()[tensor["start"] :][:16] == F32, "Если заголовок уже кончился на границе, пропускать нечего"


def test_own_alignment(task, tmp_path):
    file = build(tmp_path / "a", [("general.alignment", 4, struct.pack("<I", 256))], [("w", [4], 0, F32)], align=256)
    tensor = task.read(file)["tensors"][0]
    assert file.read_bytes()[tensor["start"] :][:16] == F32


def test_size_counts_scales(task):
    assert task.size([256, 10], 8) == 2720, "Q8_0: блок из 32 чисел занимает 34 байта"
    assert task.size([2048, 6144], 12) == 7_077_888
    assert task.size([2048, 2048], 14) == 3_440_640
    assert task.size([16], 0) == 64


def test_shape_and_type(task, tmp_path):
    tensor = task.read(build(tmp_path / "a", [], [("blk.0.ffn_up.weight", [32, 2], 8, b"\1" * 68)]))["tensors"][0]
    assert (tensor["name"], tensor["shape"], tensor["type"], tensor["bytes"]) == ("blk.0.ffn_up.weight", [32, 2], "Q8_0", 68)


def test_not_gguf(task, tmp_path):
    with pytest.raises(ValueError):
        task.read(build(tmp_path / "a", [], [], magic=b"GGML"))
    with pytest.raises(ValueError):
        task.read(build(tmp_path / "b", [], [], version=1))
