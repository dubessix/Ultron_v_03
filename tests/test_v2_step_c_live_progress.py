"""V2 Step C7: Ultron says what he is doing while tools run (like IRIS / Stonic)."""

from __future__ import annotations

import asyncio
import unittest
from unittest.mock import patch

from backend.app.core import live_progress


class FakeManager:
    def __init__(self):
        self.events = []

    async def broadcast(self, channel, event):
        self.events.append((channel, event))
        return 1


class TestLines(unittest.TestCase):
    def test_plain_short_words(self):
        self.assertEqual(live_progress.line_for("apps", {"action": "open", "name": "chrome"}), "Opening chrome")
        self.assertEqual(live_progress.line_for("list_contents", {"folderpath": "/home/debjeet-dhar/Downloads/"}),
                         "Looking inside Downloads")
        self.assertEqual(live_progress.line_for("terminal_run", {"command": "npm install"}), "Running npm install")
        self.assertEqual(live_progress.line_for("close_tab", {"which": "youtube"}), "Closing the youtube tab")
        self.assertEqual(live_progress.line_for("close_tab", {}), "Closing the tab")
        self.assertEqual(live_progress.line_for("routine", {"action": "preview", "name": "coding"}),
                         "Previewing the routine")
        self.assertEqual(live_progress.line_for("routine", {"action": "list"}), "Checking your routines")
        self.assertEqual(live_progress.line_for("routine", {"action": "run", "name": "coding"}), "Starting coding")
        self.assertIn("with some new tool", live_progress.line_for("some_new_tool", {}))

    def test_voice_never_gets_symbols(self):
        line = live_progress.line_for("terminal_run", {"command": "cat a.txt | grep {x} > out && rm -rf /tmp/*"})
        for bad in "|{}>&*/":
            self.assertNotIn(bad, line)
        self.assertLessEqual(len(line), 50)

    def test_preamble_only_when_short_plain_words(self):
        self.assertEqual(live_progress.spoken_preamble("  Opening your Downloads, Sir. "), "Opening your Downloads, Sir.")
        self.assertIsNone(live_progress.spoken_preamble(""))
        self.assertIsNone(live_progress.spoken_preamble('{"tool": "x"}'))
        self.assertIsNone(live_progress.spoken_preamble("x" * 200))
        for bad in ("Opening /home/me/Downloads", "Running `npm i`", "Opening https://x.com", "Using file_write"):
            self.assertIsNone(live_progress.spoken_preamble(bad), bad)


class TestTiming(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.manager = FakeManager()
        live_progress.set_manager(self.manager)
        self.addCleanup(live_progress.set_manager, None)

    def spoken(self):
        return [e for _c, e in self.manager.events if e["speak"]]

    async def test_quick_step_is_narrated_immediately(self):
        # The owner asked not to be left in silence while a tool runs, so even a
        # fast step is spoken from the first moment.
        with patch.object(live_progress, "SLOW_SECONDS", 0.2):
            step = await live_progress.Step("apps", {"action": "open", "name": "chrome"}, "s1").start()
            await asyncio.sleep(0.05)
            step.done()
            await asyncio.sleep(0.3)
        self.assertEqual(len(self.manager.events), 1)
        channel, event = self.manager.events[0]
        self.assertEqual(channel, "events")
        self.assertEqual(event, {"type": "ultron_progress", "text": "Processing an app request", "speak": True,
                                 "tool": "apps", "session_id": "s1"})

    async def test_slow_step_speaks_again_while_still_running(self):
        with patch.object(live_progress, "SLOW_SECONDS", 0.1):
            step = await live_progress.Step("terminal_run", {"command": "npm install"}, "s1").start()
            await asyncio.sleep(0.3)
            step.done()
        self.assertEqual([e["text"] for e in self.spoken()],
                         ["Processing a command request", "Processing a command request"])

    async def test_private_model_preamble_is_not_broadcast(self):
        with patch.object(live_progress, "SLOW_SECONDS", 0.05):
            step = await live_progress.Step("find_files", {"pattern": "x"}, "s1", "Let me look for it, Sir.").start()
            await asyncio.sleep(0.2)
            step.done()
        self.assertEqual(self.manager.events[0][1]["text"], "Processing a file search")
        self.assertTrue(self.manager.events[0][1]["speak"])
        self.assertNotIn("Let me look", str(self.manager.events))
        self.assertEqual([e["text"] for e in self.spoken()],
                         ["Processing a file search", "Processing a file search"])

    async def test_no_screen_connected_is_fine(self):
        live_progress.set_manager(None)
        step = await live_progress.Step("apps", {}, "s1").start()
        step.done()


class TestAgentLoopTalks(unittest.IsolatedAsyncioTestCase):
    async def test_native_loop_announces_each_tool(self):
        from backend.app.core.orchestrator import CognitiveOrchestrator

        manager = FakeManager()
        live_progress.set_manager(manager)
        self.addCleanup(live_progress.set_manager, None)
        orchestrator = CognitiveOrchestrator.__new__(CognitiveOrchestrator)
        orchestrator.max_agent_steps, orchestrator.max_coding_steps = 5, 5
        orchestrator._dispatch_log = lambda *a, **k: None
        orchestrator._remember_folders = lambda *a, **k: None

        async def fake_exec(call, **kwargs):
            await asyncio.sleep(0.01)
            return call["arguments"], {"success": True, "data": {"opened": True}, "error": None}

        class Router:
            async def get_completions_with_tools(self, *a, **k):
                return {"content": "Chrome is open, Sir.", "tool_calls": []}

        orchestrator.router = Router()
        orchestrator._execute_native_agent_call = fake_exec
        first = {"content": "", "tool_calls": [{"id": "c1", "name": "apps", "arguments": {"action": "open", "name": "chrome"}}]}
        out = await orchestrator._run_native_agent_loop(
            first, system_prompt="s", user_prompt="open chrome", tools=[], session_id="s9", project_id="personal",
            project_root=None, coding_turn=False, provider_for_turn="groq")
        self.assertEqual(out["content"], "Chrome is open, Sir.")
        texts = [e["text"] for _c, e in manager.events if e["type"] == "ultron_progress"]
        self.assertEqual(texts, ["Processing an app request"])
        self.assertTrue(manager.events[0][1]["speak"], "the step is narrated immediately")
        self.assertEqual(manager.events[0][1]["session_id"], "s9")


class TestBrainTalksWhileWorking(unittest.IsolatedAsyncioTestCase):
    """Rule #1: the brain writes one short line with its tool call; Ultron says it while the tool runs."""

    def test_rule_is_in_the_fixed_prompt(self):
        from backend.app.core.orchestrator import CognitiveOrchestrator

        mandate = CognitiveOrchestrator._action_mandate_block()
        self.assertIn("Talk while working", mandate)
        self.assertIn("before the tool confirms", mandate)

    async def run_loop(self, first, tool_seconds):
        from backend.app.core.orchestrator import CognitiveOrchestrator

        manager = FakeManager()
        live_progress.set_manager(manager)
        self.addCleanup(live_progress.set_manager, None)
        o = CognitiveOrchestrator.__new__(CognitiveOrchestrator)
        o.max_agent_steps, o.max_coding_steps = 5, 5
        o._dispatch_log = lambda *a, **k: None
        o._remember_folders = lambda *a, **k: None

        async def fake_exec(call, **kwargs):
            await asyncio.sleep(tool_seconds)
            return call["arguments"], {"success": True, "data": {}, "error": None}

        class Router:
            async def get_completions_with_tools(self, *a, **k):
                return {"content": "Chrome is open, Sir.", "tool_calls": []}

        o.router, o._execute_native_agent_call = Router(), fake_exec
        with patch.object(live_progress, "PREAMBLE_SECONDS", 0.05), patch.object(live_progress, "SLOW_SECONDS", 0.05):
            out = await o._run_native_agent_loop(
                first, system_prompt="s", user_prompt="open chrome", tools=[], session_id="s1",
                project_id="personal", project_root=None, coding_turn=False, provider_for_turn="groq")
        return out, [e for _c, e in manager.events if e.get("type") == "ultron_progress"]

    async def test_step_is_spoken_immediately_while_the_tool_runs(self):
        first = {"content": "Opening Chrome, Sir.",
                 "tool_calls": [{"id": "c1", "name": "apps", "arguments": {"action": "open", "name": "chrome"}}]}
        out, events = await self.run_loop(first, tool_seconds=0.2)
        self.assertEqual([(e["text"], e["speak"]) for e in events],
                         [("Processing an app request", True), ("Processing an app request", True)])
        self.assertEqual(out["content"], "Chrome is open, Sir.", "the final answer is separate")

    async def test_quick_tool_is_narrated_too(self):
        # No silence for a fast tool: the activity line is spoken at once. The
        # answer waits for it in the browser instead of talking over it.
        first = {"content": "Opening Chrome, Sir.",
                 "tool_calls": [{"id": "c1", "name": "apps", "arguments": {"action": "open", "name": "chrome"}}]}
        _out, events = await self.run_loop(first, tool_seconds=0.0)
        self.assertEqual([e["speak"] for e in events], [True])

    async def test_bad_line_falls_back_to_plain_built_line(self):
        first = {"content": "Running `ls /home`",
                 "tool_calls": [{"id": "c1", "name": "terminal_run", "arguments": {"command": "ls"}}]}
        _out, events = await self.run_loop(first, tool_seconds=0.2)
        self.assertEqual(events[0]["text"], "Processing a command request")


if __name__ == "__main__":
    unittest.main()
