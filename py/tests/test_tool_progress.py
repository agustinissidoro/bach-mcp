"""registry.threaded: a tool that takes long sends progress (Claude Code drops a call silent for 300 s),
its parameters and its errors stay as they were, and the hidden Context parameter is not in a schema."""

import os
import sys
import time
import unittest

import anyio

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from mcp.server.fastmcp import FastMCP  # noqa: E402
from mcp.shared.memory import create_connected_server_and_client_session  # noqa: E402

from bach_mcp.tools import registry  # noqa: E402


def slow(seconds: float) -> str:
    """Sleeps."""
    time.sleep(seconds)
    return "done"


def broken() -> str:
    raise ValueError("as before")


class ProgressTests(unittest.TestCase):

    def setUp(self):
        self.addCleanup(setattr, registry, "PROGRESS_SECONDS", registry.PROGRESS_SECONDS)
        registry.PROGRESS_SECONDS = 0.2
        self.app = FastMCP("t")
        self.app.add_tool(registry.threaded(slow))
        self.app.add_tool(registry.threaded(broken))

    def call(self, name, args):
        said = []

        async def go():
            async with create_connected_server_and_client_session(self.app._mcp_server) as client:
                async def heard(progress, total, message):
                    said.append(message)
                return await client.call_tool(name, args, progress_callback=heard)
        return anyio.run(go), said

    def test_a_long_tool_keeps_saying_it_works(self):
        result, said = self.call("slow", {"seconds": 0.7})
        self.assertEqual(result.content[0].text, "done")
        self.assertGreaterEqual(len(said), 2)
        self.assertTrue(all(m.startswith("slow: still working") for m in said))

    def test_a_quick_tool_says_nothing(self):
        result, said = self.call("slow", {"seconds": 0.0})
        self.assertEqual((result.content[0].text, said), ("done", []))

    def test_errors_and_schema_unchanged(self):
        result, _ = self.call("broken", {})
        self.assertTrue(result.isError)
        self.assertIn("as before", result.content[0].text)
        schema = anyio.run(self.app.list_tools)[0].inputSchema
        self.assertEqual(list(schema["properties"]), ["seconds"])


if __name__ == "__main__":
    unittest.main()
