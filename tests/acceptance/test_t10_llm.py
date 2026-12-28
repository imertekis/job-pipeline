"""T10: one narrow door to the model, usable without a key."""

import json

import pytest

anthropic = pytest.importorskip("anthropic")
httpx2 = pytest.importorskip("httpx2")
pydantic = pytest.importorskip("pydantic")
config = pytest.importorskip("job_pipeline.config")
llm = pytest.importorskip("job_pipeline.llm")

HAIKU = config.ModelChoice(name="claude-haiku-5-5", effort="low")


class Answer(pydantic.BaseModel):
    number: int


def ask(fake, check):
    return llm.ask_checked(fake, model=HAIKU, system="s", user="Pick.", schema=Answer, check=check)


def even(answer: Answer) -> list[str]:
    return [] if answer.number % 2 == 0 else ["number must be even"]


def test_a_good_answer_is_asked_for_once():
    fake = llm.FakeLLM([Answer(number=2)])
    answer, usage = ask(fake, even)
    assert answer.number == 2
    assert len(fake.calls) == 1
    assert usage.input_tokens > 0


def test_a_rejected_answer_is_asked_again_with_the_reason():
    fake = llm.FakeLLM([Answer(number=3), Answer(number=4)])
    answer, usage = ask(fake, even)
    assert answer.number == 4
    assert "number must be even" in fake.calls[1]["user"]
    assert fake.calls[1]["user"].startswith("Pick.")
    _, once = ask(llm.FakeLLM([Answer(number=2)]), even)
    assert usage.input_tokens == 2 * once.input_tokens


def test_two_rejections_are_an_error():
    fake = llm.FakeLLM([Answer(number=3), Answer(number=5)])
    with pytest.raises(llm.LLMError, match="even"):
        ask(fake, even)


def test_cost_is_counted_per_model():
    usage = llm.Usage(input_tokens=1_000_000, output_tokens=1_000_000)
    assert usage.cost_usd("claude-haiku-5-5") == pytest.approx(0.60)
    assert usage.cost_usd("claude-sonnet-5-6") == pytest.approx(12.00)


def test_a_prompt_file_needs_a_version(tmp_path):
    good, bad = tmp_path / "good.md", tmp_path / "bad.md"
    good.write_text("version: 3\n\nYou compare jobs.\n", encoding="utf-8")
    bad.write_text("You compare jobs.\n", encoding="utf-8")
    prompt = llm.Prompt.load(good)
    assert (prompt.version, prompt.system) == ("3", "You compare jobs.")
    with pytest.raises(llm.LLMError, match=r"bad\.md"):
        llm.Prompt.load(bad)


def real(text: str | None, stop_reason: str = "end_turn"):
    """The real client, talking to a prepared answer instead of the network."""
    requests = []

    def answer(request):
        requests.append(json.loads(request.content))
        body = {
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": "claude-haiku-5-5",
            "content": [] if text is None else [{"type": "text", "text": text}],
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 30, "output_tokens": 7},
        }
        return httpx2.Response(200, json=body)

    client = anthropic.Anthropic(
        api_key="test", http_client=httpx2.Client(transport=httpx2.MockTransport(answer))
    )
    return llm.AnthropicLLM(client), requests


def test_the_real_client_asks_for_our_schema():
    model, requests = real('{"number": 2}')
    answer, usage = model.ask(model=HAIKU, system="s", user="u", schema=Answer)
    assert answer == Answer(number=2)
    assert usage == llm.Usage(30, 7)
    sent = requests[0]
    assert sent["model"] == "claude-haiku-5-5"
    assert sent["output_config"]["effort"] == "low"
    assert sent["output_config"]["format"]["type"] == "json_schema"
    assert sent["max_tokens"] >= 8_000  # thinking uses up this budget too


@pytest.mark.parametrize(
    ("text", "stop_reason"),
    [(None, "max_tokens"), ('{"num', "max_tokens"), ("I cannot help with that.", "refusal")],
)
def test_an_unusable_answer_is_our_own_error(text, stop_reason):
    model, _ = real(text, stop_reason)
    with pytest.raises(llm.LLMError):
        model.ask(model=HAIKU, system="s", user="u", schema=Answer)
