"""Data parallel on one computer: 2 processes on the CPU, each takes half of the batch, then all-reduce averages the gradients.
Checks that the result is the gradient of the whole batch, and counts the bytes. About 30 seconds.

Usage: uv run python R5/6/ddp.py
"""
import os
import sys
from pathlib import Path

import torch
import torch.distributed as dist
import torch.multiprocessing as mp

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R5.mini import GPT, batch, load, weights  # noqa: E402

WORKERS = 2


def model_and_batch():
    ids, _, vocab = load()
    torch.manual_seed(0)
    return GPT(len(vocab), 64, 2, 4, 64), batch(ids, 16, 64, torch.Generator().manual_seed(0))


def worker(rank: int, folder: str):
    torch.set_num_threads(1)
    dist.init_process_group("gloo", rank=rank, world_size=WORKERS)
    model, (x, y) = model_and_batch()
    part = slice(rank * 8, rank * 8 + 8)  # every process has its own half of the batch
    model(x[part], y[part])[1].backward()
    flat = torch.cat([p.grad.flatten() for p in model.parameters()])
    dist.all_reduce(flat)  # the sum over processes, the same on every one
    flat /= WORKERS
    torch.save(flat, Path(folder) / f"grad{rank}.pt")
    dist.destroy_process_group()


if __name__ == "__main__":
    os.environ.update(MASTER_ADDR="127.0.0.1", MASTER_PORT="29511")
    folder = Path(__file__).resolve().parent
    mp.spawn(worker, args=(str(folder),), nprocs=WORKERS)
    torch.set_num_threads(1)
    model, (x, y) = model_and_batch()
    model(x, y)[1].backward()
    whole = torch.cat([p.grad.flatten() for p in model.parameters()])
    for rank in range(WORKERS):
        got = torch.load(folder / f"grad{rank}.pt")
        print(f"process {rank}: largest difference from the gradient of the whole batch {(got - whole).abs().max():.1e}")
        (folder / f"grad{rank}.pt").unlink()
    n = weights(model)
    print(f"weights {n}, gradient in float32 {4 * n / 1e6:.2f} MB; ring all-reduce sends {2 * (WORKERS - 1) / WORKERS * 4 * n / 1e6:.2f} MB from each process")
