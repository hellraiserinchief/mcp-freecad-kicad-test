# mcp-freecad-kicad-test

Testing the best **FreeCAD** and **KiCad** MCP servers to learn an AI-assisted hardware
workflow — **ideation → design → manufacturing** — toward a self-balancing, 3D-printed
robot (N20 gear motors, MPU-6050 IMU).

## What's here
- **`setup.md`** — full fresh-system setup (uv/uvx, Flatpak apps, addon, server registration).
- **`robot-plan.md`** — the full ambitious self-balancing-robot build plan (the end goal).
- **`plan-and-progress.md`** — live progress tracker.
- **`scripts/setup-servers.sh`** — clones the external MCP servers at pinned commits into
  `servers/` (gitignored).
- **`scripts/freecad_start_rpc.py`** — launches/starts the FreeCAD MCP RPC server.
- **`artifacts/`** — design outputs (STL/STEP/gerbers; large binaries gitignored).

## MCP servers under test
| Domain | Server | Role |
|---|---|---|
| FreeCAD | [neka-nat/freecad-mcp](https://github.com/neka-nat/freecad-mcp) | design + visual `get_view` loop |
| KiCad (validate) | [lamaalrajih/kicad-mcp](https://github.com/lamaalrajih/kicad-mcp) | DRC/ERC/BOM/netlist (read-only) |
| KiCad (author) | [Finerestaurant/kicad-mcp-python](https://github.com/Finerestaurant/kicad-mcp-python) | IPC-API authoring (experimental) |

## Quick start
```bash
export PATH="$HOME/.local/bin:$PATH"
./scripts/setup-servers.sh
# then follow setup.md §3–§5
```

Apps run as Flatpaks; MCP servers run on the host. See `setup.md` for the Flatpak-specific wiring.
