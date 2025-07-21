"""
Shared fixtures for pytest.
"""
from unittest.mock import patch
import pytest
from argparse import Namespace


@pytest.fixture
def mock_argparse():
    """Fixture to mock argparse."""
    with patch("argparse.ArgumentParser") as mock:
        yield mock


@pytest.fixture
def mock_asyncio_run():
    """Fixture to mock asyncio.run."""
    with patch("asyncio.run") as mock:
        yield mock


@pytest.fixture
def base_mock_args():
    """Provides a baseline mock for argparse Namespace."""
    return Namespace(
        prompt=None,
        input_file=None,
        self_improve_file=None,
        self_improve=False,
        test_model=False,
        inspect_log=None,
        critic_role=None,
        refiner_role=None,
        multi_critic_roles=None,
        strategy=None,
        redact_logs=False,
        dry_run=False,
        save_improvement=False,
        delete_input_file=False,
        debug=False,
        quick=False,  # Default for all tests
    )
