#!/usr/bin/env python3
"""Drive the FreeCAD MCP RPC to build freecad/n20_bracket.py and render it.

Sends the parametric model via execute_code, then saves an Isometric screenshot.
Re-runnable: tweak freecad/n20_bracket.py params and run again to iterate.
"""
import base64
import os
import sys
import xmlrpc.client

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.path.join(ROOT, "freecad", "n20_bracket.py")
SHOT = os.path.join(ROOT, "artifacts", "n20_bracket.png")


def main() -> int:
    code = open(MODEL).read()
    s = xmlrpc.client.ServerProxy("http://127.0.0.1:9875", allow_none=True)
    print("ping:", s.ping())

    res = s.execute_code(code)
    print("execute_code:", res)
    if not (isinstance(res, dict) and res.get("success")):
        return 1

    shot = s.get_active_screenshot("Isometric")
    if shot:
        os.makedirs(os.path.dirname(SHOT), exist_ok=True)
        with open(SHOT, "wb") as f:
            f.write(base64.b64decode(shot))
        print("screenshot ->", SHOT)
    else:
        print("screenshot: NONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
