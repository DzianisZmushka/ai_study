"""100 000 vectors: exact search against two indexes of the FAISS library. No model is needed. About a minute.

The vectors are made by a program: 500 groups with noise around them, 256 numbers each.
"""
import time

import faiss
import numpy as np

N, SIZE, K, QUESTIONS = 100_000, 256, 10, 200
rng = np.random.default_rng(0)
groups = rng.normal(size=(500, SIZE))


def make(count: int) -> np.ndarray:
    data = groups[rng.integers(len(groups), size=count)] + rng.normal(size=(count, SIZE)) * 1.5
    return (data / np.linalg.norm(data, axis=1, keepdims=True)).astype(np.float32)


data, queries = make(N), make(QUESTIONS)
faiss.omp_set_num_threads(1)


def measure(name: str, index, right=None):
    started = time.perf_counter()
    if not index.is_trained:
        index.train(data[:30_000])
    if index.ntotal == 0:
        index.add(data)
    build = time.perf_counter() - started
    started = time.perf_counter()
    found = np.vstack([index.search(q[None], K)[1] for q in queries])
    ms = (time.perf_counter() - started) / QUESTIONS * 1000
    share = 1.0 if right is None else np.mean([len(set(a) & set(b)) / K for a, b in zip(found, right)])
    print(f"{name:<28} построен за {build:5.1f} с, вопрос {ms:6.2f} мс, recall@{K} {share:.0%}")
    return found


right = measure("точный перебор", faiss.IndexFlatIP(SIZE))
ivf = faiss.IndexIVFFlat(faiss.IndexFlatIP(SIZE), SIZE, 300, faiss.METRIC_INNER_PRODUCT)
for probe in (1, 5, 20, 60):
    ivf.nprobe = probe
    measure(f"IVF, групп просмотрено {probe}", ivf, right)
hnsw = faiss.IndexHNSWFlat(SIZE, 16, faiss.METRIC_INNER_PRODUCT)
for ef in (16, 64, 256):
    hnsw.hnsw.efSearch = ef
    measure(f"HNSW, efSearch {ef}", hnsw, right)
