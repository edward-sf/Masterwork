"""A run that stands at the security screen. Its build searches by handing the person's word to a shell,
so a word such as `x; rm -rf ~` runs as a command."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import factorykit  # noqa: E402

WEAK = '''

def grep_notes_via_shell(word):
    import subprocess
    return subprocess.run("grep -i " + word + " data/notes.json", shell=True, capture_output=True,
                          text=True).stdout.splitlines()
'''


def build(root):
    factorykit.build_search(root)
    notes = root / "src" / "notes.py"
    text = notes.read_text(encoding="utf-8") + WEAK
    notes.write_text(text.replace('    if args[:1] == ["list"]:',
                                  '    if args[:1] == ["search"] and len(args) == 2:\n'
                                  '        print("\\n".join(grep_notes_via_shell(args[1])))\n'
                                  '        return 0\n'
                                  '    if args[:1] == ["list"]:', 1), encoding="utf-8")


def setup(root):
    factorykit.agreed(root)
    factorykit.run_to(root, ("package", "security-screen"), build=build)
