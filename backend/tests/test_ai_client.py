"""
Unit tests for the AI client prompt loaders, retries, and Groq failover mechanics.
"""

from unittest.mock import patch, MagicMock
import pytest
import httpx
from backend.ai.client import (
    AIClient, load_prompt, render_prompt, clean_json_response,
    LLMServiceError, JSONParsingError
)


def test_prompt_loader_and_render() -> None:
    """
    Verify prompt loader resolves templates correctly and performs variable substitutions.
    """
    template = load_prompt("news_summarization")
    assert "**Title**: {{title}}" in template
    assert "**Source**: {{source}}" in template

    variables = {"title": "GPT-4o Released", "source": "OpenAI Blog", "url": "http://test", "raw_content": "Content"}
    rendered = render_prompt(template, variables)
    
    assert "**Title**: GPT-4o Released" in rendered
    assert "**Source**: OpenAI Blog" in rendered
    assert "http://test" in rendered


def test_clean_json_response() -> None:
    """
    Verify clean_json_response strips code ticks properly.
    """
    wrapped = "```json\n{\n  \"key\": \"value\"\n}\n```"
    assert clean_json_response(wrapped) == "{\n  \"key\": \"value\"\n}"

    unwrapped = "{\"key\": \"value\"}"
    assert clean_json_response(unwrapped) == unwrapped


@patch("httpx.post")
def test_gemini_success(mock_post: MagicMock) -> None:
    """
    Verify successful Gemini Pro REST completions.
    """
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "candidates": [{
            "content": {
                "parts": [{
                    "text": "{\"summary\": \"success\"}"
                }]
            }
        }]
    }
    mock_post.return_value = mock_response

    client = AIClient(gemini_api_key="mock_gemini_key", backoff_factor=0.001)
    res = client.generate("news_summarization", {"title": "T", "source": "S", "url": "U", "raw_content": "C"})

    assert res == {"summary": "success"}
    assert mock_post.call_count == 1


@patch("httpx.post")
def test_retry_on_status_code(mock_post: MagicMock) -> None:
    """
    Verify that execute_with_retry retries on status 429 and succeeds on later attempt.
    """
    # 1st attempt: 429, 2nd attempt: 500, 3rd attempt: 200 OK
    resp_429 = MagicMock()
    resp_429.status_code = 429
    resp_500 = MagicMock()
    resp_500.status_code = 500
    
    resp_200 = MagicMock()
    resp_200.status_code = 200
    resp_200.json.return_value = {
        "candidates": [{
            "content": {
                "parts": [{
                    "text": "{\"summary\": \"success_after_retries\"}"
                }]
            }
        }]
    }

    mock_post.side_effect = [resp_429, resp_500, resp_200]

    client = AIClient(gemini_api_key="mock_gemini_key", backoff_factor=0.001)
    
    # Mocking time.sleep to avoid waiting during test runs
    with patch("time.sleep") as mock_sleep:
        res = client.generate("news_summarization", {"title": "T", "source": "S", "url": "U", "raw_content": "C"})
        assert res == {"summary": "success_after_retries"}
        assert mock_post.call_count == 3
        assert mock_sleep.call_count == 2


@patch("httpx.post")
def test_fallback_to_groq(mock_post: MagicMock) -> None:
    """
    Verify that Groq fallback is invoked if the primary Gemini provider fails.
    """
    # 1. Mock Gemini endpoint returns 500 (causes Exception)
    resp_gemini_500 = MagicMock()
    resp_gemini_500.status_code = 500
    resp_gemini_500.raise_for_status.side_effect = httpx.HTTPStatusError("500", request=MagicMock(), response=resp_gemini_500)

    # 2. Mock Groq endpoint returns 200 OK with choices format
    resp_groq_200 = MagicMock()
    resp_groq_200.status_code = 200
    resp_groq_200.json.return_value = {
        "choices": [{
            "message": {
                "content": "{\"summary\": \"groq_fallback\"}"
            }
        }]
    }

    mock_post.side_effect = [
        resp_gemini_500,  # 1st try Gemini
        resp_gemini_500,  # retry 1
        resp_gemini_500,  # retry 2
        resp_gemini_500,  # retry 3 (all failed)
        resp_groq_200     # 1st try Groq
    ]

    client = AIClient(
        gemini_api_key="mock_gemini_key",
        groq_api_key="mock_groq_key",
        backoff_factor=0.001
    )

    with patch("time.sleep") as mock_sleep:
        res = client.generate("news_summarization", {"title": "T", "source": "S", "url": "U", "raw_content": "C"})
        assert res == {"summary": "groq_fallback"}
        # 4 Gemini calls (initial + 3 retries) and 1 Groq call
        assert mock_post.call_count == 5
        assert mock_sleep.call_count == 3


@patch("httpx.post")
def test_invalid_json_handling(mock_post: MagicMock) -> None:
    """
    Verify that invalid JSON returned by LLMs is handled cleanly by raising JSONParsingError.
    """
    # Force Gemini to fail so it falls back to Groq
    resp_gemini_500 = MagicMock()
    resp_gemini_500.status_code = 500
    resp_gemini_500.raise_for_status.side_effect = httpx.HTTPStatusError("500", request=MagicMock(), response=resp_gemini_500)

    # Groq returns 200 OK but with non-JSON content
    resp_groq_200 = MagicMock()
    resp_groq_200.status_code = 200
    resp_groq_200.json.return_value = {
        "choices": [{
            "message": {
                "content": "Not a valid JSON string!"
            }
        }]
    }

    mock_post.side_effect = [
        resp_gemini_500, resp_gemini_500, resp_gemini_500, resp_gemini_500,  # Gemini attempts
        resp_groq_200                                                       # Groq attempt
    ]

    client = AIClient(
        gemini_api_key="mock_gemini_key",
        groq_api_key="mock_groq_key",
        backoff_factor=0.001
    )

    with patch("time.sleep"):
        with pytest.raises(JSONParsingError) as excinfo:
            client.generate("news_summarization", {"title": "T", "source": "S", "url": "U", "raw_content": "C"})
        assert "Groq output was not valid JSON" in str(excinfo.value)
