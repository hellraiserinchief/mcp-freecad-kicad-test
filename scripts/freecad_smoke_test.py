#!/usr/bin/env python3
"""Smoke-test the FreeCAD MCP RPC server (same XML-RPC path the MCP server uses).

Connects to 127.0.0.1:9875 (started by the FreeCADMCP addon), creates a document
and a box, runs execute_code, and saves an Isometric screenshot to artifacts/.
"""
import base64
import os
import sys
import xmlrpc.client

OUT = os.path.join(os.path.dirname(__file__), "..", "artifacts", "smoke_box.png")


def main() -> int:
    s = xmlrpc.client.ServerProxy("http://127.0.0.1:9875", allow_none=True)
    print("ping:", s.ping())

    doc = "smoke_test"
    print("create_document:", s.create_document(doc))

    box = {"Name": "SmokeBox", "Type": "Part::Box",
           "Properties": {"Length": 20.0, "Width": 20.0, "Height": 20.0}}
    print("create_object:", s.create_object(doc, box))

    code = ("import FreeCAD\n"
            "d = FreeCAD.getDocument('smoke_test')\n"
            "b = d.getObject('SmokeBox')\n"
            "result = b.Shape.Volume\n")
    print("execute_code (box volume):", s.execute_code(code))

    shot = s.get_active_screenshot("Isometric")
    if shot:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "wb") as f:
            f.write(base64.b64decode(shot))
        print(f"screenshot saved: {os.path.abspath(OUT)} ({len(shot)} b64 chars)")
    else:
        print("screenshot: NONE returned")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
