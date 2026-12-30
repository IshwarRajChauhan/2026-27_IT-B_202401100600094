"""White-box tests: one test for each path through GroqEvaluator.evaluate().

The real Groq SDK runs against a simulated HTTP server, so requests, retries and error
types are the real ones.
"""

import json

import groq
import httpx
import pytest

from resume_screener.ranking import EvaluationError, GroqEvaluator, ServiceUnavailableError

GOOD = {
    "candidate_id": "C001",
    "match_score": 82,
    "matched_skills": ["Python"],
    "missing_skills": ["Redis"],
    "justification": "Built REST endpoints in FastAPI.",
}


def reply(content, status=200, headers=None):
    if status != 200:
        return httpx.Response(status, json={"error": {"message": "problem"}}, headers=headers)
    text = content if isinstance(content, str) else json.dumps(content)
    message = {"role": "assistant", "content": text}
    choices = [{"index": 0, "finish_reason": "stop", "message": message}]
    body = {"id": "x", "object": "chat.completion", "created": 0, "model": "m", "choices": choices}
    return httpx.Response(200, json=body)


@pytest.fixture
def server():
    """Queue responses, then read the requests the SDK sent."""

    class Server:
        def __init__(self):
            self.responses, self.requests = [], []

        def handle(self, request):
            self.requests.append(json.loads(request.content))
            response = self.responses.pop(0)
            if isinstance(response, Exception):
                raise response
            return response

        def evaluator(self, max_retries=0):
            http = httpx.Client(transport=httpx.MockTransport(self.handle))
            return GroqEvaluator(groq.Groq(api_key="test", http_client=http, max_retries=max_retries), "m")

    return Server()


def test_path_1_valid_reply(server):
    server.responses = [reply(GOOD)]
    assert server.evaluator().evaluate("C001", "resume", "jd").match_score == 82
    request = server.requests[0]
    assert request["temperature"] <= 0.2
    schema = request["response_format"]["json_schema"]
    assert schema["strict"] is True
    assert schema["schema"]["additionalProperties"] is False
    assert set(schema["schema"]["required"]) == set(GOOD)


@pytest.mark.parametrize("bad", ["not json", GOOD | {"match_score": 400}, GOOD | {"candidate_id": "C999"}, ""])
def test_path_2_invalid_reply_then_valid(server, bad):
    server.responses = [reply(bad), reply(GOOD)]
    assert server.evaluator().evaluate("C001", "resume", "jd").match_score == 82
    assert len(server.requests) == 2


def test_path_3_invalid_three_times(server):
    server.responses = [reply("no")] * 3
    with pytest.raises(EvaluationError) as error:
        server.evaluator().evaluate("C001", "resume", "jd")
    assert not isinstance(error.value, ServiceUnavailableError)
    assert len(server.requests) == 3


def test_path_4_request_refused(server):
    server.responses = [reply("", 400)]
    with pytest.raises(EvaluationError) as error:
        server.evaluator().evaluate("C001", "resume", "jd")
    assert not isinstance(error.value, ServiceUnavailableError)


@pytest.mark.parametrize("failure", [reply("", 401), reply("", 500), reply("", 429), httpx.ConnectError("offline")])
def test_path_5_service_failure(server, failure):
    server.responses = [failure]
    with pytest.raises(ServiceUnavailableError):
        server.evaluator().evaluate("C001", "resume", "jd")


def test_rate_limit_is_retried(server):
    server.responses = [reply("", 429, {"retry-after": "0.01"}), reply(GOOD)]
    assert server.evaluator(max_retries=1).evaluate("C001", "resume", "jd").match_score == 82


def test_long_resume_is_shortened(server):
    server.responses = [reply(GOOD)]
    server.evaluator().evaluate("C001", "word " * 5000, "jd")
    assert server.requests[0]["messages"][1]["content"].count("word") == 1500
