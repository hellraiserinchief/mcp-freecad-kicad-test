# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project

Test harness for evaluating **FreeCAD** and **KiCad** MCP servers, used to learn an
AI-assisted hardware workflow (**ideation → design → manufacturing**) toward a
self-balancing, 3D-printed robot (N20 gear motors, MPU-6050 IMU).
The end-goal product plan is in `robot-plan.md`.

## Working agreements

- **Always ask before `git commit` or `git push`.** Stage changes and propose a message,
  but wait for explicit confirmation. Do not commit proactively, even at a clean milestone.
- Keep `plan-and-progress.md` updated as the live status tracker.
- `servers/` holds external MCP server clones — **gitignored**, reproduced at pinned commits
  via `scripts/setup-servers.sh`. Don't commit them or vendor their source.
- **One file per part — edit for changes.** Changing an existing part = edit its `freecad/*.py`
  model in place (don't split a part across files); a genuinely new part = a new `freecad/*.py`;
  throwaway exploration = inline `execute_code`, no file. `freecad/` = part models (run inside
  FreeCAD); `scripts/` = host-side tooling/drivers. See `setup.md` §3 for the full convention.
- Large design outputs (`*.stl`, `*.step`, `*.3mf`, `*.gcode`) are gitignored; small PNG
  renders may be committed as evidence.

## Layout

- `setup.md` — full fresh-system setup (uv/uvx, Flatpak apps, addon, server registration).
- `robot-plan.md` — full self-balancing-robot build plan (the end goal).
- `plan-and-progress.md` — live progress tracker.
- `scripts/` — `setup-servers.sh` (pinned clones), `freecad_start_rpc.py` (RPC bring-up),
  `freecad_smoke_test.py`, `build_n20_bracket.py` (drive FreeCAD via XML-RPC).
- `freecad/` — versioned parametric models (e.g. `n20_bracket.py`).
- `artifacts/` — design outputs (renders kept; STL/STEP/gerbers gitignored).
- `servers/` — gitignored upstream MCP servers.

## Environment (key facts)

- Ubuntu 24.04. FreeCAD 1.1.1 + KiCad 10.0.4 run as **Flatpaks**; MCP servers run on the **host**.
- `uv`/`uvx` live in `~/.local/bin`. A host shim `~/.local/bin/kicad-cli` forwards to the
  Flatpak (`flatpak run --command=kicad-cli org.kicad.KiCad`).
- FreeCAD 1.1 addons go in the **version-specific** dir
  `~/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/` (the global `Mod/` is not scanned).
- The FreeCAD MCP RPC server (neka-nat addon) listens on `127.0.0.1:9875` and needs the
  FreeCAD GUI running (screenshots use the Qt event loop).

## MCP servers

- `freecad` (neka-nat/freecad-mcp): `uvx freecad-mcp`. Tools `mcp__freecad__*`
  (`create_object`, `execute_code`, `get_view`, …). Drives the running FreeCAD GUI.
- `kicad-validate` (lamaalrajih/kicad-mcp): read-only DRC/ERC/BOM/netlist/visualization.
- `kicad-author` (Finerestaurant/kicad-mcp-python, planned/experimental): IPC-API authoring.

**Gotcha:** MCP tools load only at Claude Code session **startup**. After
`claude mcp add`, restart the session before the new `mcp__*` tools are callable. Until then,
drive FreeCAD directly via the XML-RPC client pattern in `scripts/` (no restart needed).

## Common commands

```bash
export PATH="$HOME/.local/bin:$PATH"
./scripts/setup-servers.sh                 # clone/pin external servers
flatpak run org.freecad.FreeCAD            # launch FreeCAD (then start RPC via MCP Addon workbench)
python3 scripts/freecad_smoke_test.py      # validate the FreeCAD RPC path
python3 scripts/build_n20_bracket.py       # build + render the N20 bracket
claude mcp list                            # check server connectivity
```
