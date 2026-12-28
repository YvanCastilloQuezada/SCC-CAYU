from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from scc_core.store import SQLiteStore


def test_concurrent_store_initialization_serializes_wal_setup(tmp_path):
    database = tmp_path / "concurrent-startup.sqlite3"
    barrier = Barrier(6)

    def initialize():
        barrier.wait(timeout=5)
        return SQLiteStore(database)

    with ThreadPoolExecutor(max_workers=6) as executor:
        stores = list(executor.map(lambda _: initialize(), range(6)))

    assert len(stores) == 6
    for store in stores:
        assert store.database == str(database)
