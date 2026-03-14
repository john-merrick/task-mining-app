from __future__ import annotations

from unittest.mock import patch

import httpx
import pytest

from taskmining.processor.labeller import label_episode


@pytest.fixture
def episode_args():
    return {
        "applications": ["Google Chrome", "Google Chrome"],
        "window_titles": ["Gmail - Inbox", "Gmail - Compose"],
        "duration_minutes": 5.0,
        "step_count": 15,
    }


def _mock_response(json_body: dict, status_code: int = 200) -> httpx.Response:
    resp = httpx.Response(
        status_code=status_code,
        json=json_body,
        request=httpx.Request("POST", "http://localhost:11434/api/generate"),
    )
    return resp


class TestLabelEpisodeSuccess:
    def test_returns_label_on_valid_response(self, episode_args):
        body = {"response": "Composing and reading email"}
        with patch("taskmining.processor.labeller.httpx.post", return_value=_mock_response(body)):
            result = label_episode(**episode_args)
        assert result == "Composing and reading email"

    def test_strips_whitespace(self, episode_args):
        body = {"response": "  Composing email  \n"}
        with patch("taskmining.processor.labeller.httpx.post", return_value=_mock_response(body)):
            result = label_episode(**episode_args)
        assert result == "Composing email"

    def test_deduplicates_applications(self, episode_args):
        body = {"response": "Reading email"}
        with patch("taskmining.processor.labeller.httpx.post", return_value=_mock_response(body)) as mock_post:
            label_episode(**episode_args)
        call_json = mock_post.call_args.kwargs["json"]
        assert "Google Chrome, Google Chrome" not in call_json["prompt"]
        assert "Google Chrome" in call_json["prompt"]

    def test_limits_window_titles_to_ten(self):
        titles = [f"Window {i}" for i in range(20)]
        body = {"response": "Multitasking"}
        with patch("taskmining.processor.labeller.httpx.post", return_value=_mock_response(body)) as mock_post:
            label_episode(
                applications=["App"],
                window_titles=titles,
                duration_minutes=10.0,
                step_count=30,
            )
        prompt = mock_post.call_args.kwargs["json"]["prompt"]
        assert "Window 10" not in prompt


class TestLabelEpisodeInvalid:
    def test_empty_response_returns_none(self, episode_args):
        body = {"response": ""}
        with patch("taskmining.processor.labeller.httpx.post", return_value=_mock_response(body)):
            assert label_episode(**episode_args) is None

    def test_too_long_response_returns_none(self, episode_args):
        body = {"response": "A" * 250}
        with patch("taskmining.processor.labeller.httpx.post", return_value=_mock_response(body)):
            assert label_episode(**episode_args) is None

    def test_missing_response_key_returns_none(self, episode_args):
        body = {"other_key": "value"}
        with patch("taskmining.processor.labeller.httpx.post", return_value=_mock_response(body)):
            assert label_episode(**episode_args) is None


class TestLabelEpisodeErrors:
    def test_connect_error_returns_none(self, episode_args):
        with patch(
            "taskmining.processor.labeller.httpx.post",
            side_effect=httpx.ConnectError("Connection refused"),
        ):
            assert label_episode(**episode_args) is None

    def test_timeout_returns_none(self, episode_args):
        with patch(
            "taskmining.processor.labeller.httpx.post",
            side_effect=httpx.ReadTimeout("Timed out"),
        ):
            assert label_episode(**episode_args) is None

    def test_http_500_returns_none(self, episode_args):
        resp = _mock_response({"error": "internal"}, status_code=500)
        with patch("taskmining.processor.labeller.httpx.post", return_value=resp):
            assert label_episode(**episode_args) is None

    def test_unexpected_exception_returns_none(self, episode_args):
        with patch(
            "taskmining.processor.labeller.httpx.post",
            side_effect=RuntimeError("unexpected"),
        ):
            assert label_episode(**episode_args) is None
