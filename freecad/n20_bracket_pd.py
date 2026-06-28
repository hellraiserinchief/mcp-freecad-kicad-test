"""Parametric N20 bracket — PartDesign (feature-tree) version, driven by a Spreadsheet.

Unlike `n20_bracket.py` (Part API: one baked Part::Feature, no history), this builds a
real, GUI-editable **PartDesign** feature tree, with every dimension bound by expression
to a **Params** spreadsheet:

    Params               (Spreadsheet::Sheet — edit column B, model updates on recompute)
    Body
    ├─ Profile_L         (Sketch on YZ plane)  ─► Pad_Body            (plain L, no web)
    ├─ Gusset_L          (Sketch on YZ plane)  ─► Pad_GussetL         (left edge gusset)
    ├─ Gusset_R          (Sketch on YZ plane)  ─► Pad_GussetR         (right edge gusset)
    ├─                                          ─► Fillet_Inner       (central concave edge)
    ├─ Holes_MotorFace   (Sketch on XZ plane)  ─► Pocket_MotorHoles   (shaft + 2× M1.6)
    └─ Holes_Chassis     (Sketch on XY plane)  ─► Pocket_ChassisHoles (2× M3)

Edit any value in the **Params** sheet (column B, aliased cells) and recompute — the whole
model follows. The PARAMETERS block below is the canonical source that *seeds* the sheet;
re-run this file to regenerate from scratch. (Constraints are also still draggable in the
sketch editor, but expression-bound dims are read-only there — change them in the sheet.)

Geometry note: this matches `n20_bracket.py` — a **plain L** plus **two thin edge gussets**
(GT wide, one flush with each side edge) leaving an open central channel, with a **concave
fillet** rounding the central face-plate↔base junction between the gussets.

Caveat: the inner-corner fillet edge is found by location at build time (not a stored name),
so extreme param changes that alter topology may need a re-run rather than a recompute.

Sketch-plane coordinate conventions used below (FreeCAD origin planes, MapMode FlatFace):
    YZ_Plane: sketch (u,v) -> global (0, u, v)   # u=Y, v=Z  (+ optional X attachment offset)
    XZ_Plane: sketch (u,v) -> global (u, 0, v)   # u=X, v=Z
    XY_Plane: sketch (u,v) -> global (u, v, 0)   # u=X, v=Y
"""
import os
import FreeCAD as App
import Part
import Sketcher
try:
    import Spreadsheet  # noqa: F401  (registers the Spreadsheet::Sheet object type)
except Exception:
    pass

# ---- PARAMETERS (mm) — same as n20_bracket.py; these seed the Params sheet ----
FPW = 22.0          # face plate width  (X) — pad length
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
                    # face-plate↔base junction (the central edge between the two gussets)

OUT_STL = "/home/kaustubh/code/mcp-freecad-kicad-test/artifacts/n20_bracket_pd.stl"
DOC = "n20_bracket_pd"

# Spreadsheet rows: (alias, value, description). CHOLE_Y is a sheet formula so it tracks BD.
PARAMS = [
    ('FPW', FPW, 'face plate width (X) = pad length'),
    ('FPH', FPH, 'face plate height (Z)'),
    ('THK', T, 'plate / leg / gusset-foot thickness'),  # alias 'T' is reserved by the expr parser
    ('BD', BD, 'base flange depth (Y)'),
    ('SH', SH, 'shaft-center height above base (Z)'),
    ('SHAFT_CLR_D', SHAFT_CLR_D, 'shaft/boss clearance hole dia'),
    ('MHOLE_D', MHOLE_D, 'motor mounting hole dia (M1.6)'),
    ('MHOLE_DX', MHOLE_DX, 'motor hole spacing, center-to-center (X)'),
    ('CHOLE_D', CHOLE_D, 'chassis mounting hole dia (M3)'),
    ('CHOLE_DX', CHOLE_DX, 'chassis hole spacing (X)'),
    ('CHOLE_Y', '=BD - 5', 'chassis hole position along base (Y)'),
    ('GT', GT, 'gusset thickness (X) at each side edge'),
    ('GH', GH, 'gusset height up the face plate (Z)'),
    ('GL', GL, 'gusset length along the base (Y)'),
    ('FILLET_R', FILLET_R, 'inner-corner (concave) fillet radius'),
]

# Closed plain L-profile (no web), in sketch coords (u=Y, v=Z):
L_PTS = [(0, 0), (BD, 0), (BD, T), (T, T), (T, FPH), (0, FPH)]

# Edge-gusset right-triangle, in sketch coords (u=Y, v=Z): inner corner at (T, T),
# up the plate back to (T, GH), out along the base top to (GL, T). Padded GT in X.
GUSSET_PTS = [(T, T), (T, GH), (GL, T)]


def _build_sheet(doc):
    """Create the Params spreadsheet and alias each value cell (B column)."""
    sheet = doc.addObject('Spreadsheet::Sheet', 'Params')
    sheet.set('A1', 'N20 bracket parameters (mm) — edit column B; model updates on recompute')
    sheet.set('A2', 'param'), sheet.set('B2', 'value'), sheet.set('C2', 'description')
    row = 3
    for alias, val, desc in PARAMS:
        sheet.set('A%d' % row, alias)
        sheet.set('B%d' % row, str(val))
        sheet.setAlias('B%d' % row, alias)
        sheet.set('C%d' % row, desc)
        row += 1
    doc.recompute()
    return sheet


def _origin_plane(body, axis):
    """Return the body's origin App::Plane whose normal is along axis ('X'|'Y'|'Z')."""
    target = {'X': App.Vector(1, 0, 0), 'Y': App.Vector(0, 1, 0),
              'Z': App.Vector(0, 0, 1)}[axis]
    for f in body.Origin.OriginFeatures:
        if f.TypeId == 'App::Plane':
            normal = f.Placement.Rotation.multVec(App.Vector(0, 0, 1))
            if abs(abs(normal.dot(target)) - 1.0) < 1e-6:
                return f
    raise RuntimeError(f"origin plane for axis {axis} not found")


def _attach(sketch, plane, x_offset=0.0):
    """Attach sketch flat on `plane`; for the YZ plane an x_offset shifts it along X
    (the plane normal), used to place each edge gusset at its side-edge X."""
    try:
        sketch.AttachmentSupport = [(plane, '')]
    except Exception:
        sketch.Support = [(plane, '')]   # older FreeCAD property name
    sketch.MapMode = 'FlatFace'
    if x_offset:
        # offset is along the plane's local Z (== its normal == global X for the YZ plane)
        sketch.AttachmentOffset = App.Placement(App.Vector(0, 0, x_offset), App.Rotation())


def _add_polygon(sketch, pts):
    n = len(pts)
    for i in range(n):
        a = App.Vector(pts[i][0], pts[i][1], 0)
        b = App.Vector(pts[(i + 1) % n][0], pts[(i + 1) % n][1], 0)
        sketch.addGeometry(Part.LineSegment(a, b), False)
    for i in range(n):                                   # close the wire
        sketch.addConstraint(Sketcher.Constraint('Coincident', i, 2, (i + 1) % n, 1))


def _named(sketch, constraint, name):
    """Add a dimensional constraint and give it a name so it can be expression-bound."""
    idx = sketch.addConstraint(constraint)
    sketch.renameConstraint(idx, name)
    return idx


def _constrain_L(s):
    """Fully constrain the closed 6-segment plain L-profile (geoIds 0..5 from L_PTS).

    Removes all 12 DOF: anchor v0 to origin (2) + horizontal/vertical on the axis-aligned
    edges (6) + 4 named dimensions on the remaining free coordinates.
    """
    c = Sketcher.Constraint
    s.addConstraint(c('Coincident', 0, 1, -1, 1))    # v0 -> sketch origin
    for g in (0, 2, 4):                              # bottom / base-top / leg-top edges
        s.addConstraint(c('Horizontal', g))
    for g in (1, 3, 5):                              # base-end / leg-front / leg-back edges
        s.addConstraint(c('Vertical', g))
    _named(s, c('DistanceX', 0, 2, BD), 'BD')        # v1.x = base depth
    _named(s, c('DistanceY', 1, 2, T), 'T_plate')    # v2.y = plate thickness
    _named(s, c('DistanceX', 3, 1, T), 'T_leg')      # v3.x = leg thickness
    _named(s, c('DistanceY', 4, 1, FPH), 'FPH')      # v4.y = plate height


def _constrain_gusset(s):
    """Fully constrain the right-triangle gusset (geoIds 0..2 from GUSSET_PTS).

    Removes all 6 DOF: vertical leg + horizontal foot (2) + 4 named dimensions pinning the
    inner corner at (T, T), the leg top at Z=GH and the foot end at Y=GL.
    """
    c = Sketcher.Constraint
    s.addConstraint(c('Vertical', 0))                # leg up the plate back (Y=T)
    s.addConstraint(c('Horizontal', 2))              # foot along the base top (Z=T)
    _named(s, c('DistanceX', 0, 1, T), 'T_x')        # inner corner Y = plate thickness
    _named(s, c('DistanceY', 0, 1, T), 'T_z')        # inner corner Z = base thickness
    _named(s, c('DistanceY', 0, 2, GH), 'GH')        # leg top Z = gusset height
    _named(s, c('DistanceX', 2, 1, GL), 'GL')        # foot end Y = gusset length


def _add_circle(sketch, cx, cy, r, name):
    """Add a fully-constrained, named circle: center pinned by DistanceX/Y + Radius."""
    gid = sketch.addGeometry(Part.Circle(App.Vector(cx, cy, 0), App.Vector(0, 0, 1), r), False)
    c = Sketcher.Constraint
    _named(sketch, c('DistanceX', gid, 3, cx), name + '_x')   # center x (point 3 = center)
    _named(sketch, c('DistanceY', gid, 3, cy), name + '_y')   # center y
    _named(sketch, c('Radius', gid, r), name + '_r')          # size
    return gid


def _edge_gusset(body, doc, x0, suffix):
    """Sketch + pad one edge gusset whose near face sits at global X=x0, GT thick (+X)."""
    yz = _origin_plane(body, 'X')
    sg = body.newObject('Sketcher::SketchObject', 'Gusset_' + suffix)
    _attach(sg, yz, x_offset=x0)
    _add_polygon(sg, GUSSET_PTS)
    _constrain_gusset(sg)
    doc.recompute()
    pad = body.newObject('PartDesign::Pad', 'Pad_Gusset' + suffix)
    pad.Profile = sg
    pad.Length = GT
    doc.recompute()
    return pad, sg


def build():
    if DOC in [d.Name for d in App.listDocuments().values()]:
        App.closeDocument(DOC)
    doc = App.newDocument(DOC)

    # 0) Parameter spreadsheet (seeded from the constants above)
    sheet = _build_sheet(doc)

    body = doc.addObject('PartDesign::Body', 'Body')
    doc.recompute()

    # 1) Plain L-profile -> Pad (symmetric about YZ plane => centered, total length FPW)
    s1 = body.newObject('Sketcher::SketchObject', 'Profile_L')
    _attach(s1, _origin_plane(body, 'X'))
    _add_polygon(s1, L_PTS)
    _constrain_L(s1)
    doc.recompute()
    pad = body.newObject('PartDesign::Pad', 'Pad_Body')
    pad.Profile = s1
    pad.Length = FPW
    pad.Midplane = True
    doc.recompute()

    # 2) Two edge gussets, one flush with each side face of the plate (X = ±FPW/2),
    #    each GT thick, leaving an open central channel between them.
    padGL, sgL = _edge_gusset(body, doc, -FPW / 2.0, 'L')
    padGR, sgR = _edge_gusset(body, doc, FPW / 2.0 - GT, 'R')

    # 3) Concave fillet on the central inner reentrant edge (face-plate↔base junction)
    #    exposed between the two gussets: a straight X-parallel edge at (Y=T, Z=T). Found
    #    by location on the current tip so we never hard-code edge names.
    enames = []
    for i, e in enumerate(padGR.Shape.Edges):
        if len(e.Vertexes) != 2:
            continue
        p0, p1 = e.Vertexes[0].Point, e.Vertexes[1].Point
        d = p1 - p0
        chord = d.Length                               # (Vector.normalize() mutates in place — avoid it)
        if chord < 1e-6 or abs(abs((d / chord).x) - 1.0) > 1e-3:
            continue                                   # keep only X-parallel edges
        if abs(e.Length - chord) > 1e-6:
            continue                                   # straight lines only (skip hole-rim arcs)
        my, mz = (p0.y + p1.y) / 2.0, (p0.z + p1.z) / 2.0
        if abs(my - T) < 1e-3 and abs(mz - T) < 1e-3:
            enames.append('Edge%d' % (i + 1))
    fil = body.newObject('PartDesign::Fillet', 'Fillet_Inner')
    fil.Base = (padGR, enames)
    fil.Radius = FILLET_R
    doc.recompute()

    # 4) Motor-face holes (XZ plane at Y=0) -> Pocket through the T-thick plate
    s2 = body.newObject('Sketcher::SketchObject', 'Holes_MotorFace')
    _attach(s2, _origin_plane(body, 'Y'))
    _add_circle(s2, 0, SH, SHAFT_CLR_D / 2, 'shaft')
    _add_circle(s2, MHOLE_DX / 2, SH, MHOLE_D / 2, 'mr')
    _add_circle(s2, -MHOLE_DX / 2, SH, MHOLE_D / 2, 'ml')
    doc.recompute()
    pk1 = body.newObject('PartDesign::Pocket', 'Pocket_MotorHoles')
    pk1.Profile = s2
    pk1.Type = 'ThroughAll'
    pk1.Midplane = True
    doc.recompute()

    # 5) Chassis holes (XY plane at Z=0) -> Pocket through the base thickness
    s3 = body.newObject('Sketcher::SketchObject', 'Holes_Chassis')
    _attach(s3, _origin_plane(body, 'Z'))
    _add_circle(s3, CHOLE_DX / 2, CHOLE_Y, CHOLE_D / 2, 'cr')
    _add_circle(s3, -CHOLE_DX / 2, CHOLE_Y, CHOLE_D / 2, 'cl')
    doc.recompute()
    pk2 = body.newObject('PartDesign::Pocket', 'Pocket_ChassisHoles')
    pk2.Profile = s3
    pk2.Type = 'ThroughAll'
    pk2.Midplane = True
    doc.recompute()

    # 6) Bind every dimension to the Params sheet (Params.<alias>). After this the sheet
    #    is the single source of truth — edit it and recompute.
    binds = [
        (pad, 'Length', 'Params.FPW'),
        (s1, 'Constraints.BD', 'Params.BD'),
        (s1, 'Constraints.T_plate', 'Params.THK'),
        (s1, 'Constraints.T_leg', 'Params.THK'),
        (s1, 'Constraints.FPH', 'Params.FPH'),
        (padGL, 'Length', 'Params.GT'),
        (padGR, 'Length', 'Params.GT'),
        (sgL, '.AttachmentOffset.Base.z', '-Params.FPW / 2'),
        (sgR, '.AttachmentOffset.Base.z', 'Params.FPW / 2 - Params.GT'),
        (fil, 'Radius', 'Params.FILLET_R'),
    ]
    for sg in (sgL, sgR):
        binds += [
            (sg, 'Constraints.T_x', 'Params.THK'),
            (sg, 'Constraints.T_z', 'Params.THK'),
            (sg, 'Constraints.GH', 'Params.GH'),
            (sg, 'Constraints.GL', 'Params.GL'),
        ]
    binds += [
        (s2, 'Constraints.shaft_y', 'Params.SH'),
        (s2, 'Constraints.shaft_r', 'Params.SHAFT_CLR_D / 2'),
        (s2, 'Constraints.mr_x', 'Params.MHOLE_DX / 2'),
        (s2, 'Constraints.mr_y', 'Params.SH'),
        (s2, 'Constraints.mr_r', 'Params.MHOLE_D / 2'),
        (s2, 'Constraints.ml_x', '-Params.MHOLE_DX / 2'),
        (s2, 'Constraints.ml_y', 'Params.SH'),
        (s2, 'Constraints.ml_r', 'Params.MHOLE_D / 2'),
        (s3, 'Constraints.cr_x', 'Params.CHOLE_DX / 2'),
        (s3, 'Constraints.cr_y', 'Params.CHOLE_Y'),
        (s3, 'Constraints.cr_r', 'Params.CHOLE_D / 2'),
        (s3, 'Constraints.cl_x', '-Params.CHOLE_DX / 2'),
        (s3, 'Constraints.cl_y', 'Params.CHOLE_Y'),
        (s3, 'Constraints.cl_r', 'Params.CHOLE_D / 2'),
    ]
    for obj, path, expr in binds:
        obj.setExpression(path, expr)
    doc.recompute()

    try:
        import FreeCADGui as Gui
        Gui.activeDocument().activeView().viewIsometric()
        Gui.SendMsgToActiveView("ViewFit")
    except Exception:
        pass

    os.makedirs(os.path.dirname(OUT_STL), exist_ok=True)
    import MeshPart
    mesh = MeshPart.meshFromShape(Shape=body.Shape, LinearDeflection=0.05,
                                  AngularDeflection=0.3, Relative=False)
    mesh.write(OUT_STL)
    tree = [o.Name for o in doc.Objects]
    constrained = {s.Label: bool(getattr(s, 'FullyConstrained', False))
                   for s in (s1, sgL, sgR, s2, s3)}
    return body.Shape.Volume, body.Shape.isClosed(), tree, constrained, len(binds)


_vol, _closed, _tree, _constrained, _nbinds = build()
print("PD bracket volume = %.1f mm^3 | closed=%s" % (_vol, _closed))
print("feature tree:", _tree)
print("fully-constrained sketches:", _constrained)
print("expression bindings to Params sheet:", _nbinds)
print("STL exported -> %s" % OUT_STL)
