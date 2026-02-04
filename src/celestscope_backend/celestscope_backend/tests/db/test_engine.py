"""Tests for database engine thread safety."""

import threading
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy.engine import Engine

from celestscope_backend.db.engine import get_engine


def test_get_engine_returns_engine() -> None:
    """Test that get_engine returns a valid Engine instance."""
    engine = get_engine()
    assert isinstance(engine, Engine)


def test_get_engine_singleton() -> None:
    """Test that get_engine returns the same instance on multiple calls."""
    engine1 = get_engine()
    engine2 = get_engine()
    assert engine1 is engine2


def test_get_engine_thread_safety() -> None:
    """Test that get_engine is thread-safe during concurrent initialization.

    This test verifies that when multiple threads call get_engine() simultaneously,
    only one Engine instance is created and all threads receive the same instance.
    """
    # Reset the module-level engine to test initialization
    import celestscope_backend.db.engine as engine_module

    original_engine = engine_module._engine
    engine_module._engine = None

    try:
        engines = []
        num_threads = 10

        def get_and_store_engine() -> None:
            """Get engine and store it in the list."""
            engine = get_engine()
            engines.append(engine)

        # Create multiple threads that all try to get the engine simultaneously
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = [
                executor.submit(get_and_store_engine) for _ in range(num_threads)
            ]
            for future in futures:
                future.result()

        # All threads should have received the same engine instance
        assert len(engines) == num_threads
        assert all(engine is engines[0] for engine in engines)

    finally:
        # Restore original engine
        engine_module._engine = original_engine


def test_get_engine_concurrent_access() -> None:
    """Test that multiple threads can safely use the engine concurrently."""
    engine = get_engine()
    errors = []
    num_threads = 20

    def use_engine() -> None:
        """Try to use the engine and catch any errors."""
        try:
            # Just verify we can access engine properties without errors
            _ = engine.url
            _ = engine.pool
            _ = engine.dialect
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=use_engine) for _ in range(num_threads)]

    for thread in threads:
        thread.start()

    for thread in threads:
        thread.join()

    # No errors should have occurred
    assert len(errors) == 0
