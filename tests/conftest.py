import pytest

from meddesk.db import Repository
from meddesk.llm import MockClient


@pytest.fixture
def repo():
    """A fresh in-memory database for every test."""
    return Repository("sqlite://")


@pytest.fixture
def client():
    return MockClient()
