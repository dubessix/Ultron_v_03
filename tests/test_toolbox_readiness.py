"""Offline toolbox contract checks: no real tool execution or provider calls."""

import json
from unittest.mock import patch

import pytest

from backend.app.brain.llm_router import LLMRouter
from backend.app.core.orchestrator import CognitiveOrchestrator
from backend.app.tools.context_builder import ToolContextBuilder
from backend.app.tools.tool_catalog import build_tool_menu, menu_tool_ids
from backend.app.tools.tool_registry import ToolRegistry


IDS = ToolRegistry().get_registered_ids()


@pytest.fixture(scope="module")
def registry():
    registry = ToolRegistry()
    # Import/construct metadata only; fail immediately if a constructor tries to
    # spawn a process or use these common network connection paths.
    with patch("subprocess.Popen", side_effect=AssertionError("no subprocess")), \
         patch("socket.create_connection", side_effect=AssertionError("no network")), \
         patch("socket.socket.connect", side_effect=AssertionError("no network")):
        for tool_id in IDS:
            assert registry.get_tool(tool_id) is not None, tool_id
    return registry


@pytest.mark.parametrize("tool_id", IDS)
def test_each_registered_tool_exposes_a_valid_matching_schema_and_unwraps(tool_id, registry):
    tool = registry.get_tool(tool_id)
    assert tool.id == tool_id
    meta = CognitiveOrchestrator._tool_metadata_item(tool)
    assert meta["tool_id"] == tool_id
    assert meta["input_schema"].get("type") == "object"
    assert isinstance(meta["input_schema"].get("properties", {}), dict)
    # Check local transformations, not provider acceptance or model choice.
    for openai_style in (True, False):
        converted = LLMRouter._native_tool_schema(meta, openai_style=openai_style)
        decl = converted["function"] if openai_style else converted
        assert decl["name"] == tool_id
        assert decl["parameters"]["type"] == "object"
        json.dumps(converted)
    call = {"id": "dummy", "name": "use_tool", "arguments": {"tool": tool_id, "arguments_json": "{}"}}
    unwrapped, error = CognitiveOrchestrator._unwrap_meta_call(call, registry)
    assert error is None
    assert unwrapped["name"] == tool_id
    assert unwrapped["arguments"] == {}
    assert unwrapped["wire_name"] == "use_tool"
    # Empty arguments do not imply execution is valid. Nothing is executed here.


def test_menu_matches_registry_exactly_and_adding_custom_id_is_visible():
    listed = menu_tool_ids()
    assert len(listed) == len(set(listed))
    assert set(listed) == set(IDS)
    assert "example_custom_tool" in build_tool_menu([*IDS, "example_custom_tool"])


@pytest.mark.parametrize(("prompt", "tool_id"), [
    ("Kolkata ka mausam batao", "weather_tool"),
    ("आज कोलकाता का मौसम बताओ", "weather_tool"),
    ("mujhe paani peene ki yaad dila dena", "manage_reminder"),
    ("मुझे पानी पीने की याद दिला देना", "manage_reminder"),
    ("yaad rakhna ki mujhe neela rang pasand hai", "manage_memory"),
    ("याद रखना मुझे नीला रंग पसंद है", "manage_memory"),
    ("gaana bajao", "play_music"),
    ("गाना बजाओ", "play_music"),
])
def test_common_hinglish_hindi_tool_hints(prompt, tool_id):
    selected = ToolContextBuilder.select_relevant_tool_ids(prompt, IDS)
    assert tool_id in selected
    assert len(selected) <= ToolContextBuilder.MAX_RELEVANT_TOOLS


def test_bad_or_unknown_meta_call_is_not_accepted(registry):
    def unwrap(name, raw):
        return CognitiveOrchestrator._unwrap_meta_call(
            {"id": "dummy", "name": "use_tool", "arguments": {"tool": name, "arguments_json": raw}}, registry
        )
    assert "not valid JSON" in unwrap("file_read", "{")[1]
    assert "Unknown tool" in unwrap("missing_not_a_real_tool", "{}")[1]


def test_prompt_guidance_does_not_request_silent_calendar_or_blind_retry():
    rules = CognitiveOrchestrator._action_mandate_block()
    assert "not permission to create a calendar event" in rules
    assert "only when requested or approved" in rules
    assert "never blindly retry" in rules
    assert "ask before saving a newly mentioned fact" in rules
    # Prompt guidance is not a substitute for code-enforced authorization.
