# Distribution status and first-user plan

## Current surfaces

- GitHub (public, MIT): https://github.com/kumar-miskin/apiverify
- PyPI: https://pypi.org/project/apiverify/0.1.9/ (`python -m pip install apiverify==0.1.9`)
- Run the 0.1.9 MCP server directly from PyPI: `uvx --from apiverify==0.1.9 apiverify-mcp`
- The [official MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.kumar-miskin%2Fapiverify) still lists 0.1.8 as the latest entry. A direct PyPI install is how to try 0.1.9.

Being listed is not agent selection. Agents only call tools that are in their config or
instructions. A registry entry makes the server findable by a developer or by a client
that browses the registry. It does not make any agent use it.

## Demo (real output, checked after publishing)
    apiverify requests.exceptions.JSONDecodeError --package requests --version 2.26.0   -> not_found
    apiverify requests.exceptions.JSONDecodeError --package requests --version 2.27.0   -> verified
An agent writing against requests 2.26 that imports JSONDecodeError would hit ImportError;
this answers that from the release's own source, with the artifact sha256.

## First-user plan
1. Instructions snippet for AGENTS.md / CLAUDE.md / Cursor rules: "Before using an API you
   are unsure exists in the pinned version, call verify_python_api." This is what gets a
   tool called.
2. Use it ourselves on real pinned-version failures (issues where an agent used a symbol
   missing in the installed version) and record hits and misses.
3. Only after an independent evaluation (no tool vs Context7 vs apiverify, on
   version-specific questions) share numbers, including losses. No benchmark exists yet.
4. A hosted endpoint only if local use shows demand.

## Not measured
Kwarg and deprecation signals are unscored. No Context7 comparison. No evidence yet that
anyone would pay.
