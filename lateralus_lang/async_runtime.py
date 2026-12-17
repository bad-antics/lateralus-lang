from concurrent.futures import ThreadPoolExecutor
from functools import reduce as _reduce
from itertools import islice

def _chunked(iterable, n):
    iterator = iter(iterable)
    while True:
        chunk = list(islice(iterator, n))
        if not chunk:
            break
        yield chunk

def parallel_reduce(fn, iterable, initial=None, workers=4):
    """
    Parallel version of functools.reduce that chunks the input iterable
    and processes chunks in parallel using a thread pool.
    """
    items = list(iterable)
    if not items:
        return initial if initial is not None else _reduce(fn, [])

    # Determine chunk size based on worker count and item length
    chunk_size = max(1, len(items) // workers)
    chunks = list(_chunked(items, chunk_size))

    def reduce_chunk(chunk):
        return _reduce(fn, chunk)

    with ThreadPoolExecutor(max_workers=workers) as executor:
        partials = list(executor.map(reduce_chunk, chunks))

    if initial is not None:
        total = _reduce(fn, partials, initial)
    else:
        total = _reduce(fn, partials)

    return total