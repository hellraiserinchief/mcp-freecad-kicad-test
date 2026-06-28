"""Parametric N20 gear-motor mount bracket (FreeCAD / Part).

An L-shaped face-mount bracket: a vertical plate that bolts to the N20's two
front M1.6 holes (shaft passes through a clearance hole), and a horizontal base
flange that bolts to the robot chassis deck.

Run inside FreeCAD (it's sent to the FreeCAD MCP RPC via execute_code). On run it
builds the solid, fits the view, and exports an STL to artifacts/.

NOTE: dimensions are typical Pololu-style N20 values — VERIFY against your actual
motor before printing (gearbox face ~12x10 mm, M1.6 holes ~10 mm apart, 3 mm
D-shaft). Tweak the PARAMETERS block and re-run to iterate.
"""
import os
import FreeCAD as App
import Part

# ---- PARAMETERS (mm) ----
FPW = 22.0          # face plate width  (X)
FPH = 20.0          # face plate height (Z)
T = 3.0             # plate thickness
BD = 18.0           # base flange depth (Y)
SH = 12.0           # shaft-center height above base (Z)
SHAFT_CLR_D = 7.0   # shaft/boss clearance hole dia
MHOLE_D = 1.8       # N20 mounting hole clearance dia (M1.6)
MHOLE_DX = 10.0     # N20 mounting hole spacing, center-to-center (X)
CHOLE_D = 3.4       # chassis mounting hole dia (M3)
CHOLE_DX = 14.0     # chassis hole spacing (X)
CHOLE_Y = BD - 5.0  # chassis hole position along base (Y)
GT = 3.0            # gusset thickness (X) at each side edge
GH = 14.0           # gusset height up the face plate (Z)
GL = 12.0           # gusset length along the base (Y)
FILLET_R = 2.5      # inner-corner fillet radius — relieves bending stress at the
                    # face-plate↔base junction (the central edge between gussets)

OUT_STL = "/home/kaustubh/code/mcp-freecad-kicad-test/artifacts/n20_bracket.stl"
DOC = "n20_bracket"


def build():
    doc = App.getDocument(DOC) if DOC in [d.Name for d in App.listDocuments().values()] \
        else App.newDocument(DOC)
    for o in list(doc.Objects):
        doc.removeObject(o.Name)

    # L-bracket = vertical face plate + horizontal base flange
    face = Part.makeBox(FPW, T, FPH, App.Vector(-FPW / 2, 0, 0))
    base = Part.makeBox(FPW, BD, T, App.Vector(-FPW / 2, 0, 0))
    bracket = face.fuse(base)

    # Corner gussets: right-triangle prisms in the inner L-corner at each side edge.
    # Triangle (in Y-Z) from the inner corner up the plate back (Y=T) and out along
    # the base top (Z=T); extruded GT in X. Placed flush with the side faces, clear
    # of the central holes.
    def gusset(x0):
        tri = Part.makePolygon([
            App.Vector(x0, T, T), App.Vector(x0, T, GH),
            App.Vector(x0, GL, T), App.Vector(x0, T, T)])
        return Part.Face(tri).extrude(App.Vector(GT, 0, 0))

    for x0 in (-FPW / 2, FPW / 2 - GT):
        bracket = bracket.fuse(gusset(x0))

    # Fillet the inner reentrant corner (face plate <-> base junction) to relieve
    # the main bending-stress concentration. Round only the central inner edge that
    # is exposed between the two gussets: a straight X-parallel edge at (Y=T, Z=T).
    inner = []
    for e in bracket.Edges:
        if len(e.Vertexes) != 2:
            continue
        p0, p1 = e.Vertexes[0].Point, e.Vertexes[1].Point
        d = p1 - p0
        chord = d.Length                          # (Vector.normalize() mutates in place — avoid it)
        if chord < 1e-6 or abs(abs((d / chord).x) - 1.0) > 1e-3:
            continue                              # keep only X-parallel edges
        if abs(e.Length - chord) > 1e-6:
            continue                              # straight lines only (skip hole-rim arcs)
        mid = (p0 + p1) * 0.5
        if abs(mid.y - T) < 1e-3 and abs(mid.z - T) < 1e-3:
            inner.append(e)
    if inner:
        bracket = bracket.makeFillet(FILLET_R, inner)

    # Shaft clearance hole through the face plate (axis +Y)
    bracket = bracket.cut(
        Part.makeCylinder(SHAFT_CLR_D / 2, T + 2, App.Vector(0, -1, SH), App.Vector(0, 1, 0)))

    # Two N20 mounting holes flanking the shaft (axis +Y)
    for dx in (-MHOLE_DX / 2, MHOLE_DX / 2):
        bracket = bracket.cut(
            Part.makeCylinder(MHOLE_D / 2, T + 2, App.Vector(dx, -1, SH), App.Vector(0, 1, 0)))

    # Two chassis mounting holes in the base flange (axis +Z)
    for dx in (-CHOLE_DX / 2, CHOLE_DX / 2):
        bracket = bracket.cut(
            Part.makeCylinder(CHOLE_D / 2, T + 2, App.Vector(dx, CHOLE_Y, -1), App.Vector(0, 0, 1)))

    obj = doc.addObject("Part::Feature", "N20_Bracket")
    obj.Shape = bracket
    doc.recompute()

    try:
        import FreeCADGui as Gui
        Gui.activeDocument().activeView().viewIsometric()
        Gui.SendMsgToActiveView("ViewFit")
    except Exception:
        pass

    os.makedirs(os.path.dirname(OUT_STL), exist_ok=True)
    import MeshPart
    mesh = MeshPart.meshFromShape(Shape=bracket, LinearDeflection=0.05,
                                  AngularDeflection=0.3, Relative=False)
    mesh.write(OUT_STL)
    return bracket.Volume, OUT_STL


_vol, _stl = build()
print("N20 bracket volume = %.1f mm^3" % _vol)
print("STL exported -> %s" % _stl)
