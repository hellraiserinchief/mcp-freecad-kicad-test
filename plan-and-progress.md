# Plan & Progress

Live tracker for testing the FreeCAD & KiCad MCP servers (AI-assisted robot workflow).
Full plan: `~/.claude/plans/i-want-to-test-mighty-thimble.md`. Setup: `setup.md`.
Ambitious end-goal build plan: `robot-plan.md`.

Legend: ✅ done · 🟡 in progress · ⬜ todo · ⏸️ blocked (needs user/GUI)

## Phase 0 — Host tooling
- ✅ Install uv/uvx (0.11.25, `~/.local/bin`)
- ✅ Verify `uvx --version`

## Repo scaffolding
- ✅ `.gitignore`, `scripts/setup-servers.sh` (pinned SHAs), `setup.md`, `robot-plan.md`, README, this tracker
- ✅ `git init` + initial commit

## Phase 1 — FreeCAD MCP (neka-nat/freecad-mcp)
- ✅ Clone server (pinned `63acb30`)
- ✅ Install addon → **versioned** Flatpak Mod dir (`…/v1-1/Mod/FreeCADMCP`; global `Mod` is not scanned by 1.1)
- ✅ `claude mcp add freecad` → **✔ Connected**
- ✅ FreeCAD restarted → RPC Server running (127.0.0.1:9875)
- ✅ Smoke test PASSED: ping → create doc → box → `execute_code` → `get_view` screenshot (`artifacts/smoke_box.png`) via `scripts/freecad_smoke_test.py`
- ✅ **MCP-tool path validated** (after Claude session restart): `mcp__freecad__execute_code` + `mcp__freecad__get_view` drive FreeCAD conversationally
- ✅ Artifact: parametric **N20 motor mount bracket** (`freecad/n20_bracket.py`, driver `scripts/build_n20_bracket.py`) — L-bracket, shaft hole + 2× M1.6 motor holes + 2× M3 chassis holes. Render `artifacts/n20_bracket.png`.
- ✅ Export + validate STL: 22×18×20 mm, watertight/manifold (`artifacts/n20_bracket.stl`)
- ✅ Iterated via MCP: added **corner gussets** (vol 2124.8 → 2421.8 mm³); verified in Right view
- ⬜ (opt) MPU-6050 GY-521 tray
- 🟡 Manufacturing: STL validated printable; slice in SuperSlicer GUI (headless CLI needs a printer profile)

## Phase 2 — KiCad MCP validation (lamaalrajih/kicad-mcp)
- ✅ Clone server (pinned `98c9ea4`)
- ✅ `make install` venv (py3.10) + `.env` (KICAD_SEARCH_PATHS = project dir)
- ✅ Wire `kicad-cli` via host shim `~/.local/bin/kicad-cli` → `flatpak run --command=kicad-cli`
- ✅ `claude mcp add kicad-validate` → **✔ Connected**
- ⬜ Smoke test: needs a sample KiCad project + Claude session restart to load `mcp__kicad-validate__*` tools
- ⬜ Artifact: control-board schematic (MCU + MPU-6050 + dual N20 driver) → ERC/BOM

## Phase 3 — KiCad MCP authoring (Finerestaurant/kicad-mcp-python) — stretch
- ⬜ Enable KiCad IPC API (Preferences → Plugins)
- ⬜ Set up server + `.env`; `claude mcp add kicad-author`
- ⬜ Test `get_board_status` screenshot + one footprint/track edit

## Notes / findings
- FreeCAD already running with `filesystems=host` + `shared=network` → localhost RPC OK.
- Record what worked vs flaked (esp. Flatpak socket behavior) in `NOTES.md`.
