# Distribution status and first-user plan

## Shipped (verified 2026-11-26)
0.1.8 fixes specific re-export and submodule shadowing cases (see CHANGELOG.md). 0.1.7 (coverage: sdists with source under `lib/`, such as PyYAML 6, now resolve; independently evaluated). 0.1.6 was a corrective release for a wrong kind or existence verdict when a name is both defined and imported in one module; independently evaluated, with a documented coverage cost on try/except import fallbacks; see README for limits, including the TYPE_CHECKING gray zone and the lib/ plus lib3/ ambiguity). 0.1.0, 0.1.1 and 0.1.2 are marked deprecated in the MCP registry; 0.1.3 is deprecated there too. Library batches: all 14 libraries now scored in our own sampled runs (even samples of public names, not exhaustive), 0 wrong after the 0.1.4 fix. Batch 3 (own runs, sampled, 150 names per version, installed 0.1.4 code on main): click 8.0.4/8.1.7, pygments 2.14.0/2.18.0, tabulate 0.8.10/0.9.0, six 1.15.0/1.16.0, toml 0.10.1/0.10.2, cachetools 4.2.4/5.3.3, certifi 2022.12.7/2024.7.4, filelock 3.9.1/3.15.4: 0 wrong; abstention is high on some (six about 77%, toml about 59%). Batch 4 (same method, 0 wrong, 0.1.4 code): requests 2.28.2/2.32.3, docutils 0.19/0.21.2, mako 1.2.4/1.3.5, pydantic 1.10.17/2.8.2 (54% abstained), sqlalchemy 1.4.52/2.0.31 (73% abstained), pyyaml 6.0.1 only (5.4.1 failed to install; all sampled names abstained). No reliability or agent-benefit claims are made; see README.

- GitHub (public, MIT): https://github.com/kumar-miskin/apiverify
- PyPI: https://pypi.org/project/apiverify/0.1.8/  (`pip install apiverify`; MCP: `uvx --from apiverify apiverify-mcp`; if uv reports no matching version right after a release, add `--no-cache`)
- Official MCP registry: `io.github.kumar-miskin/apiverify` v0.1.8 (0.1.4 through 0.1.7 not deprecated); v0.1.0 to v0.1.3 deprecated
  (`curl 'https://registry.modelcontextprotocol.io/v0/servers?search=apiverify'`)

Being listed is not agent selection. Agents only call tools that are in their config or
instructions. A registry entry makes the server findable by a developer or by a client
that browses the registry. It does not make any agent use it.

## Demo (real output, checked after publishing)
    apiverify requests.exceptions.JSONDecodeError --package requests --version 2.26.0   -> not_found
    apiverify requests.exceptions.JSONDecodeError --package requests --version 2.27.0   -> verified
An agent writing against requests 2.26 that imports JSONDecodeError would hit ImportError;
this answers that from the release's own source, with the artifact sha256.

## Proposed first-user plan (NOT done, no outreach made)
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
