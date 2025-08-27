"""Test configuration for Skyglass end-to-end tests."""

import pytest


@pytest.fixture
def sample_fixture():
    """Sample fixture for e2e tests."""
    return "test_data"
