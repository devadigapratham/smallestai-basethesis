import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Set dummy API key for tests before importing config
os.environ.setdefault("GROQ_API_KEY", "test_key_for_testing")

# Mock mem0 before any imports
sys.modules['mem0'] = MagicMock()
mock_mem0_class = MagicMock()
mock_mem0_instance = MagicMock()
mock_mem0_instance.add = MagicMock(return_value={"id": "test_memory_id"})
mock_mem0_instance.search = MagicMock(return_value={"results": []})
mock_mem0_instance.get_all = MagicMock(return_value=[])
mock_mem0_instance.delete = MagicMock()
mock_mem0_class.from_config.return_value = mock_mem0_instance
sys.modules['mem0'].Memory = mock_mem0_class

@pytest.fixture(autouse=True)
def mock_openai():
    with patch('openai.OpenAI') as mock:
        mock_instance = Mock()
        
        # Mock chat.completions.create to return a proper response
        mock_chat = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock()]
        mock_completion.choices[0].message = MagicMock()
        mock_completion.choices[0].message.content = "This is a test response about fees and benefits."
        mock_chat.create.return_value = mock_completion
        mock_instance.chat = MagicMock()
        mock_instance.chat.completions = mock_chat
        
        mock.return_value = mock_instance
        yield mock_instance

@pytest.fixture(autouse=True)
def mock_mem0():
    yield mock_mem0_instance
