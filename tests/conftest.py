import pytest
from unittest.mock import Mock, patch, MagicMock
import sys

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
