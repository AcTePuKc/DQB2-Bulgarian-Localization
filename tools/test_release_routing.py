"""Test independent packaging routes without compiling or accessing Nexus."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import release


class ReleaseRoutingTest(unittest.TestCase):
    def test_version_and_packages(self):
        v=release.verify_source()
        k=release.keyboard_version()
        self.assertRegex(k,r"^[0-9]+\.[0-9]+\.[0-9]+$")
        expected={"localization":[f"DQB2-Bulgarian-Localization-{v}.zip"],
                  "keyboard":[f"DQB2-Bulgarian-Keyboard-{k}.zip"]}
        expected["all"]=expected["localization"]+expected["keyboard"]
        for route, names in expected.items():
            with self.subTest(route=route), tempfile.TemporaryDirectory() as tmp:
                out=Path(tmp)
                def archive(name, files):
                    path=out/name
                    path.write_bytes(name.encode())
                    return path
                with patch.object(release,"OUT",out), patch.object(release,"run") as run, patch.object(release,"archive",side_effect=archive):
                    release.build(route)
                self.assertEqual({p.name for p in out.iterdir()},set(names)|{"SHA256SUMS.txt"})
                self.assertEqual([line.split(maxsplit=1)[1] for line in (out/"SHA256SUMS.txt").read_text().splitlines()],names)
                self.assertIn("tools/test_keyboard_compatibility.py",run.call_args_list[0].args[0])
                invoked=" ".join(str(call.args[0]) for call in run.call_args_list)
                self.assertEqual("tools/bulgarian_setup.py" in invoked,route!="keyboard")
                self.assertEqual("tools/bulgarian_keyboard_launcher.py" in invoked,route!="localization")


if __name__=="__main__": unittest.main()
