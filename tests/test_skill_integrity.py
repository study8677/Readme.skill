"""Offline checks for package metadata, embedded scripts and local documentation."""

from __future__ import annotations

import ast
import io
import json
import re
import shlex
import subprocess
import sys
import tempfile
import tokenize
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skills/readme-skill/SKILL.md"
SKILL = SKILL_PATH.read_text(encoding="utf-8")
PLUGIN = ROOT / ".claude-plugin"
READ_ONLY = "?mode=ro&immutable=1"

# Numeric SemVer components cannot have leading zeroes, except in build metadata.
NUMBER = r"(?:0|[1-9][0-9]*)"
IDENTIFIER = rf"(?:{NUMBER}|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
SEMVER = (rf"{NUMBER}\.{NUMBER}\.{NUMBER}(?:-{IDENTIFIER}(?:\.{IDENTIFIER})*)?"
          r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")


def reject_constant(token):
    raise ValueError(f"invalid JSON constant {token}")


def manifest(filename):
    return json.loads((PLUGIN / filename).read_text(encoding="utf-8"), parse_constant=reject_constant)


def python_heredocs(text):
    # Include command substitutions and named delimiters such as PYTHON and PYEND.
    opener = r"""\bpython3\b[^\n]*?<<(-?)[ \t]*(['"]?)(\w+)\2[ \t]*\n"""
    for match in re.finditer(opener, text):
        line = text.count("\n", 0, match.start()) + 1
        tabs = r"\t*" if match[1] else ""
        end = re.compile(rf"^{tabs}{match[3]}$", re.MULTILINE).search(text, match.end())
        if not end:
            raise AssertionError(f"Unclosed heredoc at SKILL.md line {line}")
        yield line, match, end


def python_scripts(text=SKILL):
    for line, match, end in python_heredocs(text):
        body = text[match.end():end.start()]
        yield line, re.sub(r"^\t+", "", body, flags=re.MULTILINE) if match[1] else body
    inline = r"""\bpython3[ \t]+-c[ \t]+('[^']*'|"(?:\\.|[^"\\])*")"""
    for match in re.finditer(inline, text):
        yield text.count("\n", 0, match.start()) + 1, shlex.split(match[1])[0]


def python_sources():
    for line, source in python_scripts():
        yield f"SKILL.md:{line}", source
    for path in (SKILL_PATH.parent / "scripts").glob("*.py"):
        yield str(path.relative_to(ROOT)), path.read_text(encoding="utf-8")


def check_python39(source, label):
    tree = ast.parse(source, filename=label, feature_version=(3, 9))
    compile(tree, label, "exec")
    # Newer parsers can accept parenthesized context managers even in 3.9 mode.
    # Ignore commas nested in ordinary calls such as with (open(path, "r")) as f.
    previous, depth = None, 0
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type in (tokenize.COMMENT, tokenize.NL):
            continue
        if depth:
            if depth == 1 and token.string in (",", "as"):
                raise AssertionError(f"{label}:{token.start[0]} parenthesized context managers")
            if token.string in ("(", "[", "{"):
                depth += 1
            elif token.string in (")", "]", "}"):
                depth -= 1
        elif previous == "with" and token.string == "(":
            depth = 1
        previous = token.string

    deferred = any(isinstance(node, ast.ImportFrom) and node.module == "__future__"
                   and any(name.name == "annotations" for name in node.names) for node in tree.body)
    for node in ast.walk(tree):
        expression: ast.expr | None
        # Future annotations never defer the class argument of a runtime type check.
        if (isinstance(node, ast.Call) and len(node.args) >= 2
                and ast.unparse(node.func) in ("isinstance", "issubclass", "builtins.isinstance", "builtins.issubclass")):
            expression = node.args[1]
        elif not deferred and isinstance(node, (ast.arg, ast.AnnAssign)):
            expression = node.annotation
        elif not deferred and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            expression = node.returns
        else:
            continue
        if expression and any(isinstance(part, ast.BitOr) for part in ast.walk(expression)):
            raise AssertionError(f"{label}:{node.lineno} evaluated union")


def check_sqlite_python(source):
    tree = ast.parse(source)
    connects = {"sqlite3.connect"}
    assignments: dict[str, list[ast.expr]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for name in node.names:
                if name.name == "sqlite3":
                    connects.add((name.asname or name.name) + ".connect")
        elif isinstance(node, ast.ImportFrom) and node.module == "sqlite3":
            connects.update(name.asname or name.name for name in node.names if name.name == "connect")
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            assignments.setdefault(node.targets[0].id, []).append(node.value)

    def assigned_value(expr):
        if isinstance(expr, ast.Name):
            values = assignments.get(expr.id, [])
            if len(values) == 1 and values[0].lineno <= expr.lineno:
                return values[0]
        return expr

    count = 0
    for call in ast.walk(tree):
        if not isinstance(call, ast.Call) or ast.unparse(call.func) not in connects:
            continue
        count += 1
        keywords = {kw.arg: kw.value for kw in call.keywords}
        database = call.args[0] if call.args else keywords.get("database")
        prefix = f"SQLite connection on line {call.lineno}"
        if database is None:
            raise AssertionError(f"{prefix} missing database")
        uri = keywords.get("uri")
        if not isinstance(uri, ast.Constant) or uri.value is not True:
            raise AssertionError(f"{prefix} requires uri=True")
        # SQLite interprets a plain path plus query parameters as a filename,
        # even with uri=True. Check the encoded file URI as well as its suffix.
        database = assigned_value(database)
        if isinstance(database, ast.Constant) and isinstance(database.value, str):
            if re.fullmatch(r"file:[^?#]+" + re.escape(READ_ONLY), database.value):
                continue
            raise AssertionError(f"{prefix} requires a read-only file URI")
        if isinstance(database, ast.BinOp) and isinstance(database.op, ast.Add):
            base, tail = database.left, database.right
        elif (isinstance(database, ast.JoinedStr) and len(database.values) == 2
              and isinstance(database.values[0], ast.FormattedValue)
              and database.values[0].format_spec is None and database.values[0].conversion == -1):
            base, tail = database.values[0].value, database.values[1]
        else:
            raise AssertionError(f"{prefix} requires a read-only file URI")
        base = assigned_value(base)
        if not (isinstance(base, ast.Call) and isinstance(base.func, ast.Attribute)
                and base.func.attr == "as_uri" and isinstance(tail, ast.Constant) and tail.value == READ_ONLY):
            raise AssertionError(f"{prefix} requires as_uri() followed by {READ_ONLY}")
    return count


def check_sqlite_cli(shell):
    # Python imports inside a heredoc are not shell invocations of sqlite3.
    for _, opener, end in reversed(list(python_heredocs(shell))):
        shell = shell[:opener.end()] + shell[end.end():]
    # Keep quotes so the test can distinguish "$db" from word-splitting $db.
    takes_value = {"-cmd", "-init", "-separator", "-newline", "-nullvalue", "-vfs"}
    count = 0
    in_helper = False
    for line in shell.replace("\\\n", " ").splitlines():
        if line.strip() == "readme_sqlite() {":
            in_helper = True
        elif line.strip() == "}":
            in_helper = False
        if line.lstrip().startswith("#") or not re.search(r"\b(sqlite3|readme_sqlite)[ \t]+", line):
            continue
        tokens = shlex.shlex(line, posix=False, punctuation_chars=True)
        tokens.whitespace_split = True
        for command in tokens:
            if re.search(r"""=['"]sqlite3$""", command):
                raise AssertionError(f"SQLite command stored as a string in {line}")
            if command == "readme_sqlite" and not re.fullmatch(r'"\$\w+"', next(tokens, "")):
                raise AssertionError(f"Unquoted SQLite path in {line}")
            if command != "sqlite3":
                continue
            count += 1
            argument = next(tokens, "")
            while argument.startswith("-"):
                if argument.replace("--", "-", 1) in takes_value:
                    next(tokens, None)
                argument = next(tokens, "")
            # Dynamic paths must go through the tested Path.as_uri() helper.
            if in_helper and argument == '"${uri}' + READ_ONLY + '"':
                continue
            if argument.startswith(("'", '"')) and argument[-1] == argument[0]:
                literal = argument[1:-1]
                if re.fullmatch(r"file:[^?#$]+" + re.escape(READ_ONLY), literal):
                    continue
            raise AssertionError(f"Expected a quoted read-only file URI in {line}")
    return count


def local_links(content):
    content = re.sub(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", "", content, flags=re.MULTILINE | re.DOTALL)
    targets = re.findall(r"""(?:\]\(|^\[[^\n\]]+\]:[ \t]*|(?:src|href)=["'])([^\s)"']+)""",
                         content, re.MULTILINE)
    for target in targets:
        url = urlsplit(target)
        if not url.scheme and not url.netloc and url.path:
            yield unquote(url.path)


class SkillIntegrityTests(unittest.TestCase):
    def test_plugin_and_marketplace(self):
        plugin = manifest("plugin.json")
        marketplace = manifest("marketplace.json")
        self.assertEqual(plugin["name"], "readme-skill")
        self.assertRegex(plugin["version"], rf"\A{SEMVER}\Z")
        listing, = [entry for entry in marketplace["plugins"] if entry["name"] == plugin["name"]]
        self.assertEqual(listing["source"], "./")
        self.assertEqual(listing.get("version", plugin["version"]), plugin["version"])
        self.assertEqual(marketplace["name"], "study8677")
        self.assertEqual(marketplace["owner"], plugin["author"])
        self.assertTrue(plugin["author"]["name"].strip())
        self.assertEqual(plugin["author"]["url"], "https://github.com/study8677")
        repository = plugin["author"]["url"] + "/Readme.skill"
        for key in ("homepage", "repository"):
            self.assertEqual(plugin[key], repository)
            self.assertEqual(listing.get(key, repository), repository)

    def test_skill_frontmatter(self):
        frontmatter = re.match(r"\A---\n(.*?)\n---\n", SKILL, re.DOTALL)
        if frontmatter is None:
            self.fail("Missing SKILL.md frontmatter")
        # Read the top-level name and folded description used by this skill.
        fields = frontmatter[1]
        names = re.findall(r"^name:[ \t]*(\S+)[ \t]*$", fields, re.MULTILINE)
        self.assertEqual(names, [manifest("plugin.json")["name"]])
        description = re.search(r"^description:[ \t]*(.*)((?:\n[ \t]+.*)*)", fields, re.MULTILINE)
        if description is None:
            self.fail("Missing skill description")
        value = description[1].strip()
        if value in (">", "|", ">-", "|-"):
            value = description[2].strip()
        self.assertNotIn(value, ("", '""', "''", "null", "~"))

    def test_python_heredocs_are_compatible_with_39(self):
        self.assertTrue(list(python_scripts()))
        sources = list(python_sources())
        for path in (ROOT / "tests").glob("*.py"):
            sources.append((path.name, path.read_text(encoding="utf-8")))
        for label, source in sources:
            with self.subTest(source=label):
                check_python39(source, label)

    def test_python_script_extraction(self):
        text = ("python3 - <<-'PY'\n\tif True:\n\t    pass\n\tPY\n"
                "x=$(python3 -c 'print(1)')\n" 'python3 -c "print(2)"\n')
        self.assertEqual(list(python_scripts(text)),
                         [(1, "if True:\n    pass\n"), (5, "print(1)"), (6, "print(2)")])
        with self.assertRaisesRegex(AssertionError, "Unclosed heredoc"):
            list(python_scripts("python3 <<PY\npass\n\tPY\n"))

    def test_python39_guard(self):
        future = "from __future__ import annotations\n"
        check_python39(future + "x: int | str\nisinstance(x, (int, str))", "deferred")
        check_python39('with (open("a", "r")) as f, open("b") as g:\n    pass', "grouped")
        for source in ("with (\n    open('a') as a,\n    open('b') as b,\n):\n    pass",
                       "with (a, b):\n    pass", "x: int | str", "isinstance(x, int | str)",
                       future + "isinstance(x, int | str)", future + "issubclass(cls, A | B)"):
            with self.subTest(source=source), self.assertRaises((AssertionError, SyntaxError)):
                check_python39(source, "invalid")

    def test_sqlite_cli_uses_immutable_read_only_uris(self):
        shells = re.findall(r"^```(?:bash|sh)\n(.*?)^```", SKILL, re.MULTILINE | re.DOTALL)
        self.assertGreater(sum(check_sqlite_cli(shell) for shell in shells), 0)

    def test_documented_shell_templates_parse_after_substitution(self):
        shells = re.findall(r"^```(?:bash|sh)\n(.*?)^```", SKILL, re.MULTILINE | re.DOTALL)
        self.assertTrue(shells)
        placeholders = (r"<(?:YYYY-MM-DD|human-readable label, [^>]+|filesystem-safe slug, [^>]+"
                        r"|candidate-paths|resolved-plan-files|resolved-plan-file-count|encoded)>")
        for block in shells:
            with self.subTest(first_line=block.splitlines()[0]):
                result = subprocess.run(["bash", "-n"], input=re.sub(placeholders, "sample", block),
                                        encoding="utf-8", capture_output=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotRegex(block, r""">\s*["']?/tmp/""")

    def test_editor_storage_paths(self):
        for editor in ("Cursor", "Trae"):
            variable = editor.upper() + "_WS"
            block, = re.findall(r'^case "\$OSTYPE" in\n(?:  .*\n)+esac\n' + variable + r'=.*$',
                                SKILL, re.MULTILINE)
            for platform, root in (("darwin", "/Home/Library/Application Support"),
                                   ("linux-gnu", "/Linux Config"), ("msys", "/App Data")):
                with self.subTest(platform=platform, editor=editor):
                    result = subprocess.run(
                        ["bash", "-eu", "-c", block + f'\necho "${variable}"'],
                        env={"OSTYPE": platform, "HOME": "/Home", "XDG_CONFIG_HOME": "/Linux Config",
                             "APPDATA": "/App Data"},
                        capture_output=True, encoding="utf-8", check=True,
                    )
                    self.assertEqual(result.stdout.strip(), f"{root}/{editor}/User/workspaceStorage")

    def test_sqlite_helper_passes_one_encoded_uri(self):
        helper, = re.findall(r"^readme_sqlite\(\) \{.*?^\}", SKILL, re.MULTILINE | re.DOTALL)
        # Capture the actual argument vector without requiring the sqlite3 CLI.
        script = ('python3() { "$PYTHON" "$@"; }\n'
                  'sqlite3() { printf "%s\\n" "$@"; }\n' + helper + '\nreadme_sqlite "$1" "SELECT 1"')
        with tempfile.TemporaryDirectory() as home:
            path = Path(home).resolve() / "Application Support" / "db #1?%25.sqlite"
            path.parent.mkdir()
            path.touch()
            args = ["bash", "-eu", "-c", script, "test", str(path)]
            result = subprocess.run(args, env={"PYTHON": sys.executable}, capture_output=True, encoding="utf-8", check=True)
            self.assertEqual(result.stdout.splitlines(), ["-readonly", path.as_uri() + READ_ONLY, "SELECT 1"])
            for suffix in ("-wal", "-journal"):
                sidecar = Path(str(path) + suffix)
                sidecar.write_bytes(b"pending")
                result = subprocess.run(args, env={"PYTHON": sys.executable}, capture_output=True, encoding="utf-8", check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn("journal", result.stderr)
                self.assertEqual(sidecar.read_bytes(), b"pending")
                sidecar.unlink()

    def test_sqlite_cli_guard(self):
        shell = ('  # sqlite3 foo.db\n'
                 "python3 - <<'PY'\nfrom sqlite3 import connect\nPY\n"
                 'x=$(sqlite3 -readonly -separator "|" "file:/Application Support/db' + READ_ONLY + '" ".tables")')
        self.assertEqual(check_sqlite_cli(shell), 1)
        for command in ("sqlite3 -readonly foo.db", 'sqlite3 "file:$db?mode=ro&immutable=1"',
                        'sqlite3 "${uri}?mode=ro&immutable=1"', 'sqlite3 $db',
                        'readme_sqlite $db ".tables"', """TSQ='sqlite3 file:'"$db"'?mode=ro&immutable=1'"""):
            with self.subTest(command=command), self.assertRaises(AssertionError):
                check_sqlite_cli(command)

    def test_sqlite_python_uses_immutable_read_only_uris(self):
        count = 0
        for label, source in python_sources():
            with self.subTest(source=label):
                count += check_sqlite_python(source)
        self.assertGreater(count, 0)

    def test_sqlite_python_guard(self):
        valid = ('import sqlite3 as sq\nfrom sqlite3 import connect as db\n'
                 'uri = path.as_uri()\n'
                 'full_uri = uri + "?mode=ro&immutable=1"\n'
                 'sq.connect(database=full_uri, uri=True)\n'
                 'db(f"{uri}?mode=ro&immutable=1", uri=True)')
        self.assertEqual(check_sqlite_python(valid), 2)
        for source in ("import sqlite3 as sq\nsq.connect(path)",
                       "from sqlite3 import connect\nconnect(database=path, uri=True)",
                       "from sqlite3 import connect as db\ndb(path)",
                       "sqlite3.connect(database=path)", "sqlite3.connect(uri=True)",
                       'sqlite3.connect("path?mode=ro&immutable=1", uri=True)',
                       'sqlite3.connect(path + "?mode=ro&immutable=1", uri=True)',
                       'sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)',
                       'sqlite3.connect(path.as_uri() + "?mode=rw#?mode=ro&immutable=1", uri=True)',
                       'sqlite3.connect("file:db#lost?mode=ro&immutable=1", uri=True)',
                       'sqlite3.connect(path if cond else "?mode=ro&immutable=1", uri=True)',
                       'sqlite3.connect(f"file:db?mode=ro&immutable=1{extra}", uri=True)',
                       'sqlite3.connect("file:db?mode=ro&immutable=1", uri=False)'):
            with self.subTest(source=source), self.assertRaisesRegex(AssertionError, "SQLite connection"):
                check_sqlite_python(source)

    def test_readme_local_links_and_images(self):
        for filename in ("README.md", "README.en.md", "examples/yearly/README.md",
                         "examples/yearly/README.en.md", "skills/readme-skill/SKILL.md"):
            doc = ROOT / filename
            targets = list(local_links(doc.read_text(encoding="utf-8")))
            self.assertTrue(targets, filename)
            for target in targets:
                with self.subTest(filename=filename, target=target):
                    path = (doc.parent / target).resolve()
                    self.assertIn(ROOT, path.parents)
                    self.assertTrue(path.is_file(), str(path))

    def test_link_examples_inside_fences_are_ignored(self):
        text = ("```md\n[label](./example.md)\n```\n[real](../a%20b.md#section)\n"
                "~~~html\n<img src='example.png'>\n~~~\n![poster](poster.svg)")
        self.assertEqual(list(local_links(text)), ["../a b.md", "poster.svg"])
