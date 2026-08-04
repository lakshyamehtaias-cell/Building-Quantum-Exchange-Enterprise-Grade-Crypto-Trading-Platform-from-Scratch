import time
import collections
import concurrent.futures
from typing import Dict, List, Any, Optional, Callable

class LazySliceList:
    """
    Simulates virtual scrolling and lazy-loaded lists.
    Avoids loading millions of items unless they are sliced or requested.
    """
    def __init__(self, data_generator: Callable[[int], Any], total_size: int):
        self.data_generator = data_generator
        self.total_size = total_size
        self._cache: Dict[int, Any] = {}

    def __len__(self) -> int:
        return self.total_size

    def __getitem__(self, index: Any) -> Any:
        if isinstance(index, slice):
            start, stop, step = index.indices(self.total_size)
            return [self._get_item(i) for i in range(start, stop, step or 1)]
        elif isinstance(index, int):
            if index < 0:
                index += self.total_size
            return self._get_item(index)
        else:
            raise TypeError("Index must be an integer or slice.")

    def _get_item(self, index: int) -> Any:
        if index < 0 or index >= self.total_size:
            raise IndexError("Index out of range.")
        if index not in self._cache:
            # Lazy load on-demand
            self._cache[index] = self.data_generator(index)
        return self._cache[index]


class IntelligentCache:
    """
    LRU (Least Recently Used) cache for analytical query results.
    Adheres to configurable memory allocation and entry limits.
    """
    def __init__(self, max_entries: int = 1000):
        self.max_entries = max_entries
        self.cache = collections.OrderedDict()

    def get(self, key: str) -> Optional[Any]:
        if key not in self.cache:
            return None
        # Move to end to represent recently used
        val = self.cache.pop(key)
        self.cache[key] = val
        return val

    def set(self, key: str, value: Any):
        if key in self.cache:
            self.cache.pop(key)
        elif len(self.cache) >= self.max_entries:
            # Pop oldest item (first item)
            self.cache.popitem(last=False)
        self.cache[key] = value

    def clear(self):
        self.cache.clear()


class PerformanceOptimizer:
    """
    Coordinates multi-threaded parallel query execution,
    lazy viewport scrolling, and background cache refresh.
    """
    def __init__(self, max_workers: int = 4, cache_limit: int = 500):
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=max_workers)
        self.query_cache = IntelligentCache(max_entries=cache_limit)
        self.background_jobs = []

    def execute_parallel_queries(self, queries: List[Callable[[], Any]]) -> List[Any]:
        """Runs multiple query tasks in parallel using ThreadPoolExecutor."""
        futures = [self.executor.submit(q) for q in queries]
        return [f.result() for f in concurrent.futures.as_completed(futures)]

    def lazy_dataset_view(self, size: int) -> LazySliceList:
        """Returns a lazy-loaded list representing a dataset of given size."""
        def dummy_generator(index: int) -> Dict[str, Any]:
            return {
                "row_id": index,
                "metric_a": index * 1.5,
                "metric_b": (index % 100) * 10,
                "category": f"Cat_{index % 5}"
            }
        return LazySliceList(dummy_generator, size)

    def trigger_background_refresh(self, update_func: Callable[[], Any]):
        """Runs a background refresh job asynchronously."""
        future = self.executor.submit(update_func)
        self.background_jobs.append(future)
        return future

    def cleanup(self):
        """Cleans up executor thread pool resources."""
        self.executor.shutdown(wait=False)
