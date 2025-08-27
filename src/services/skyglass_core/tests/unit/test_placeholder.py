"""Placeholder unit tests for Skyglass Core package."""

from skyglass_core.placeholder import placeholder


def test_sample_fixture(sample_fixture: str):
    """Test using sample fixture from conftest."""
    assert sample_fixture == "test_data"
    assert placeholder() == "placeholder1"
