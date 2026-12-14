"""Guard the browser entry module against accidental Node-only dependencies."""
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "web" / "game_runtime.mjs"


class BrowserRuntimeBoundaryTests(unittest.TestCase):
    def test_runtime_has_no_node_builtin_imports(self):
        source = RUNTIME.read_text(encoding="utf-8")
        self.assertNotRegex(source, r"""from\\s+['"]node:""")
        self.assertNotRegex(source, r"""import\\(['"]node:""")

    def test_combat_roster_is_loaded_as_browser_native_json_module(self):
        source = RUNTIME.read_text(encoding="utf-8")
        self.assertIn(
            "import combatTablePayload from '../data/original_combat_tables.json' with { type: 'json' };",
            source,
        )
        self.assertNotIn("readFileSync", source)
        self.assertNotIn("createHash", source)

    def test_runtime_module_imports_under_node_without_polyfills(self):
        completed = subprocess.run(
            ["node", "--input-type=module", "-e",
             "await import('./web/game_runtime.mjs'); process.stdout.write('loaded')"],
            cwd=ROOT, text=True, capture_output=True, check=True, timeout=30,
        )
        self.assertEqual(completed.stdout, "loaded")


if __name__ == "__main__":
    unittest.main()
