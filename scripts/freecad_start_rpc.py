# Run inside the FreeCAD GUI to start the neka-nat MCP RPC server (127.0.0.1:9875).
# Usage (fresh GUI instance):  flatpak run org.freecad.FreeCAD /path/to/freecad_start_rpc.py
# The addon dir is already on sys.path once FreeCAD has loaded the FreeCADMCP workbench.
import os
import sys

# Inside the Flatpak sandbox the app data dir is mapped to ~/.local/share.
# FreeCAD 1.1 uses the version-specific data dir, so the addon lives under v1-1/Mod.
_mod = os.path.expanduser("~/.local/share/FreeCAD/v1-1/Mod/FreeCADMCP")
if os.path.isdir(_mod) and _mod not in sys.path:
    sys.path.insert(0, _mod)

try:
    from rpc_server import rpc_server
    print(rpc_server.start_rpc_server())  # binds 127.0.0.1:9875
except Exception as e:  # noqa: BLE001
    import FreeCAD
    FreeCAD.Console.PrintError(f"Failed to start MCP RPC server: {e}\n")
