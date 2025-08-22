"""
Pytest configuration for Voice Agent tests.
"""

import os
import sys
import pytest
from pathlib import Path

# Add the parent directory to the path to import shared modules
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent))

# Test configuration
pytest_plugins = []

def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "unit: marks tests as unit tests"
    )
    config.addinivalue_line(
        "markers", "database: marks tests that require database"
    )
    config.addinivalue_line(
        "markers", "livekit: marks tests that require LiveKit"
    )
    config.addinivalue_line(
        "markers", "slow: marks tests as slow running"
    )

@pytest.fixture(scope="session")
def test_env():
    """Set up test environment variables."""
    # Set test environment variables
    os.environ["TESTING"] = "true"
    return os.environ

@pytest.fixture(scope="session")
def test_data_dir():
    """Return path to test data directory."""
    return Path(__file__).parent / "data"

@pytest.fixture(scope="session")
def sample_lead_data():
    """Sample lead data for testing."""
    return {
        "name": "Test Lead",
        "phone": "+1234567890",
        "email": "test@example.com",
        "status": "new",
        "source": "test"
    }

@pytest.fixture(scope="session")
def sample_call_data():
    """Sample call data for testing."""
    return {
        "lead_id": "test-lead-id",
        "room_name": "test-room-123",
        "purpose": "test call",
        "outcome": "successful",
        "agent_name": "test-agent"
    }
