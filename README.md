<!-- mcp-name: io.github.kumar-miskin/apiverify -->
# apiverify

[![kumar-miskin/apiverify MCP server](https://glama.ai/mcp/servers/kumar-miskin/apiverify/badges/score.svg)](https://glama.ai/mcp/servers/kumar-miskin/apiverify) [![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/kumar-miskin/apiverify)

**Current PyPI release: [0.1.10](https://pypi.org/project/apiverify/0.1.10/).**
It fixes false `not_found` answers in 0.1.9 for instance attributes assigned by
unpacking (`self.x, self.y = ...`), loops or context managers. See [the changelog](CHANGELOG.md) for release history and limits.

Does this Python API exist in this exact package version? apiverify answers from the
published source of that version, not from docs or model memory.

Three answers only:

- `verified`: found in the source. Returns a file and line, plus signature or
  deprecation evidence when found. Kind
  `instance attribute` means it is assigned on `self` in a method, not necessarily on the class itself.
- `not_found`: every lookup path was followed and the name is absent from the release's source, within the
  supported syntax boundary below. This is a source-only result, not a runtime guarantee.
- `cannot_verify`: the answer depends on something static analysis cannot settle
  (module-level `__getattr__`, a base class or re-export from outside the package,
  a file that will not parse). The agent should not assume either way.

It downloads the release from PyPI, checks the sha256 PyPI lists for it, unpacks it
safely, and reads it with `ast`. It never imports or runs package code. No dependencies.

## Try it

Install the checker, then ask about the version in your lockfile. The checks below
fetch package source from PyPI; they do not install Requests or Tenacity.

```sh
python -m pip install apiverify==0.1.10
apiverify requests.exceptions.JSONDecodeError -v 2.26.0  # not_found
apiverify requests.exceptions.JSONDecodeError -v 2.27.0  # verified
apiverify tenacity.retry.retry_if_exception_type -v 9.1.2  # cannot_verify
```

The CLI prints JSON. Exit codes: `0` for `verified`, `1` for `not_found`,
and `2` for `cannot_verify`. If the distribution and import names differ,
pass `--package`, for example `apiverify PIL.Image.open -v 10.0.0 --package pillow`.
Omit `-v` only if you mean the latest release, not your installed version.

## As an MCP server (stdio)

Tool: `verify_python_api` with `symbol`, `version`, optional `package`, `kwargs`.
Run the server from the pinned PyPI release: `uvx --from apiverify==0.1.10 apiverify-mcp`.
`apiverify-mcp` is the command, not a separate PyPI package.
Needs [uv](https://docs.astral.sh/uv/) installed. Config location and shape differ per client; checked against each client's docs on 2026-11-26:

- Claude Code: `claude mcp add apiverify -- uvx --from apiverify==0.1.10 apiverify-mcp`
- Claude Desktop (`claude_desktop_config.json`) and Cursor (`mcp.json`) both use a top-level `mcpServers` object:

```json
{ "mcpServers": { "apiverify": { "command": "uvx", "args": ["--from", "apiverify==0.1.10", "apiverify-mcp"] } } }
```

- VS Code / Copilot: its config format is changing; use its guided "Add Server" flow, choose "Command (stdio)" and enter the run command above. Not tested by us.
- Other MCP clients: add a stdio server with that command. Not tested by us.

We tested the pinned command over stdio (`initialize`, `tools/list`, and three
`tools/call` checks). We have not tested it inside each client above.

(From a clone you can also use `python -m apiverify.mcp_server`.)

Suggested line for an agent's instructions file (AGENTS.md / CLAUDE.md):
"Before calling a library API you are not certain exists in the project's pinned
version, call verify_python_api. Treat cannot_verify as unknown, not as yes."

## Tried it?

[Share a trial or report a wrong answer on GitHub](https://github.com/kumar-miskin/apiverify/issues/new/choose).
A package, exact version, dotted name, and the result are enough to start. If the
answer looks wrong, say what you expected and why. No private code or logs needed.

## What was tested

`python -m unittest discover -s tests` runs the offline fixtures. All 50 tests
passed for 0.1.10. The earlier 0.1.9 pilot ran 330 existence probes under Python 3.10.12
with lxml 6.2.1 present for Beautiful Soup. It used two versions each of FastAPI
(0.115.6, 0.116.1), Beautiful Soup (4.12.3, 4.13.4), Tenacity (8.5.0, 9.1.2),
and jsonschema (4.22.0, 4.24.0):
191 scored matches, 139 abstentions, no scored mismatches or unscored probes.
That is a sample of existence checks, not a statement about all names, keyword
arguments, signatures, or runtime behavior in other environments.
See [the changelog](CHANGELOG.md), [`eval/`](eval/), and the limits below.

## Supported syntax boundary (a static checker, not a Python interpreter)

`verified` / `not_found` are only returned for plain module-level code: `def`, `class`, simple assignments,
`import` / `from ... import` (including relative and star imports inside the same artifact), plain-name
base classes, `Class.attr = value` at module level, and literal `__slots__`. The checker may
return `cannot_verify` when it detects patterns that can add, remove or hide a
name: conditional definitions (version/platform/feature checks, unless
both branches define it), `TYPE_CHECKING`-only names, `del`, class or alias rebinding, class decorators,
metaclasses, `__getattr__`, `globals()`/`exec`/`eval`/`setattr`, loops that assign attributes, and external
base classes or re-exports. It cannot see another module patching the class at import time.

## Limits

- Python on PyPI only. No JavaScript, Rust or Go yet.
- Static analysis. The checker abstains when it recognizes dynamic behavior it cannot resolve. It may miss patterns outside the supported syntax.
- Not scored in the eval: keyword-argument checks, deprecation signals, and
  `instance attribute` results.
- Sampled evaluations include many names that exist in at least one tested version and
  relatively few made-up names. They are not a benchmark for detecting invented APIs.
- It has not been compared against Context7 or any retrieval tool. That comparison
  needs an agent harness and model spend, and is not done.
- No evidence yet that developers would pay for it or that agents call it unprompted.
- Needs network access to pypi.org and files.pythonhosted.org. Artifacts are cached in
  `$APIVERIFY_CACHE`.

## Reaching agents

See `DISTRIBUTION.md`.
