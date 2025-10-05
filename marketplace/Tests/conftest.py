# conftest.py (pytest configuration)
import pytest
import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

def pytest_configure(config):
    """Configure pytest"""
    # Add custom markers
    config.addinivalue_line("markers", "slow: mark test as slow running")
    config.addinivalue_line("markers", "integration: mark test as integration test")
    config.addinivalue_line("markers", "unit: mark test as unit test")
    config.addinivalue_line("markers", "mock: mark test as using mocks")

# Run all tests: pytest -v
# Run specific test: pytest -v test_models.py::TestUserModel::test_user_creation
# Run with coverage: pytest --cov=app --cov=models --cov=forms --cov-report=html