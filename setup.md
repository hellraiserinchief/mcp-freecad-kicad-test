# Setup — fresh system

Everything needed to bring this project up on a clean machine (Ubuntu 24.04, x86_64).
Goal: drive **FreeCAD** and **KiCad** from Claude via MCP servers, for an AI-assisted
self-balancing-robot workflow (ideation → design → manufacturing).

> Both CAD apps run as **Flatpaks**; the MCP servers run on the **host**. That split drives
> most of the quirks below.

---

## 0. Prerequisites (host)

| Tool | Why | Install |
|---|---|---|
| Flatpak + Flathub | runs FreeCAD/KiCad | `sudo apt install flatpak` then add Flathub remote |
| git | clone MCP servers | `sudo apt install git` |
| Python ≥ 3.10 | MCP servers | Ubuntu 24.04 ships 3.12 |
| **uv / uvx** | run the Python MCP servers | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Claude Code | MCP client | already installed |

After installing uv, ensure it's on PATH (the installer adds `~/.local/bin`):
```bash
export PATH="$HOME/.local/bin:$PATH"   # add to ~/.bashrc
uvx --version    # expect 0.11.x+
```

## 1. CAD/EDA apps (Flatpak)

```bash
flatpak install -y flathub org.freecad.FreeCAD      # FreeCAD 1.1.x
flatpak install -y flathub org.kicad.KiCad          # KiCad 10.x (+ libraries)
```
Launch with `flatpak run org.freecad.FreeCAD` / `flatpak run org.kicad.KiCad`.

Slicer (manufacturing step): SuperSlicer AppImage in `~/appimages/` (or any FDM slicer).

Key Flatpak paths:
- FreeCAD data: `~/.var/app/org.freecad.FreeCAD/data/FreeCAD/`
- FreeCAD addons (Mod): `~/.var/app/org.freecad.FreeCAD/data/FreeCAD/Mod/`
- KiCad config: `~/.var/app/org.kicad.KiCad/config/kicad/`

## 2. Clone the MCP servers (pinned)

```bash
./scripts/setup-servers.sh      # clones into ./servers/ at pinned commits (gitignored)
```
Pinned: `neka-nat/freecad-mcp`, `lamaalrajih/kicad-mcp`. (KiCad authoring server added later.)

## 3. FreeCAD MCP (neka-nat/freecad-mcp)

The runtime MCP server comes from PyPI (`uvx freecad-mcp`) — no clone needed at runtime.
Only the **in-app addon** must be installed into FreeCAD.

1. **Install addon** into the Flatpak Mod dir. FreeCAD 1.1 uses a **version-specific**
   data dir (`v1-1`), so it must go in `v1-1/Mod` (the global `Mod/` is NOT scanned):
   ```bash
   cp -r servers/freecad-mcp/addon/FreeCADMCP \
     ~/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/FreeCADMCP
   ```
   Confirm the active dir with:
   `flatpak run --command=freecadcmd org.freecad.FreeCAD -c "import FreeCAD;print(FreeCAD.getUserAppDataDir())"`
   (Alternatively: FreeCAD → Tools → Addon Manager → search "MCP".)
2. **Register the server** with Claude Code:
   ```bash
   claude mcp add freecad -- uvx freecad-mcp
   # token-saving variant: ... uvx freecad-mcp --only-text-feedback
   ```
3. **Start it in FreeCAD** (must be running for the RPC to connect):
   - Launch/restart FreeCAD GUI → switch to the **FreeCAD MCP** workbench →
     click **Start RPC Server** (binds `127.0.0.1:9875`).
   - The server needs the GUI event loop (screenshots use Qt), so headless won't work.
4. Verify: `claude mcp list` → `freecad … ✔ Connected`. In a Claude chat, create a box and
   ask for `get_view` — you should get a rendered screenshot back.

## 4. KiCad MCP — validation (lamaalrajih/kicad-mcp) — read-only

DRC/ERC/BOM/netlist/visualization. Works on project **files** (no IPC socket needed).

```bash
cd servers/kicad-mcp
make install                 # creates .venv via uv
cp .env.example .env         # set KICAD_SEARCH_PATHS=... (where your .kicad_pro live)
```
Register:
```bash
claude mcp add kicad-validate -- \
  "$PWD/servers/kicad-mcp/.venv/bin/python" "$PWD/servers/kicad-mcp/main.py"
```
Flatpak note: features needing `kicad-cli` (DRC/ERC/gerbers) must call the sandboxed CLI —
`flatpak run --command=kicad-cli org.kicad.KiCad <args>`. Wire this path in `.env` if asked;
otherwise the server falls back to text parsing of `.kicad_sch`/`.kicad_pcb`.

## 5. KiCad MCP — authoring (experimental, stretch)

`Finerestaurant/kicad-mcp-python` via the official **IPC API** (`kicad-python`).

1. KiCad → **Preferences → Plugins** → enable the **IPC API server**; keep KiCad running.
2. Set up the server (uv/poetry venv), configure `.env` (`KICAD_CLI_PATH`, `PCB_PATHS`).
3. `claude mcp add kicad-author -- <python> <main.py>`.
4. `kicad-python` auto-detects the Flatpak socket; if not, export
   `KICAD_API_SOCKET` / `KICAD_API_TOKEN` (from the running KiCad) into the server env.

> Authoring is early-stage. Rely on §4 validation + the KiCad GUI for anything that must be correct.

## 6. Sanity checklist

- [ ] `uvx --version` works
- [ ] `flatpak run org.freecad.FreeCAD` / `org.kicad.KiCad` launch
- [ ] `claude mcp list` shows `freecad ✔` (with FreeCAD running + RPC started)
- [ ] FreeCAD: create box → `get_view` returns a screenshot
- [ ] `claude mcp list` shows `kicad-validate ✔`; DRC runs on a sample project
