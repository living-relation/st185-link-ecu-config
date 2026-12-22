#!/usr/bin/env python
"""Car body outline for the .tbh whole-car layout underlay (Dan L2 a, 2026-12-17: "trace it from the repair manual").

A top view of the ST185 in car mm, the frame of the layout tree's `tree_mm` and the placement editors: x forward of the
front axle line (front +), y from the car centreline (driver / LH side -), drawn front of the car to the RIGHT and the
driver side UP. The repair manual has no top view of the whole body, so this is a line drawing traced from what it has:
  - the under-body plan (body manual DI-7, Under Body All Trac/4WD; the picture every placement editor shows, placed at
    car mm [-3455.6, -809.1, 4262.1, 1664.1]): the floor pinchweld outline, the rear end and the front end;
  - "Toyota Celica ST185 Specifications": overall width 1745 mm, wheelbase 2525 mm, track 1475 / 1440 mm,
    tyres 215/50R15 (596 mm across, 215 mm wide). Overall length 4430 mm includes the bumper covers: drawn dashed,
    approximate (the manual gives no front / rear split): the front cover ends at +960, past the approved front bumper
    corridor (x 846.5), and the rear cover takes the rest of the 4430 (Dan 2026-12-22: the front harness looked to run
    through the bumper with the covers left off).
The firewall, dash, seats, console and trunk are approximate zones placed from the harness tree's own car-mm spots
(bulkhead and pedal at the firewall, cluster and column at the dash, CSB3 in the console, the rear seat edge, the trunk
battery and relay block), labelled "approx.". Nothing here is a measured dimension of those parts.

    python docs/harness/tools/draw_car_outline.py     write docs/harness/tbh/car-outline.png (needs Pillow)

gen_tbh.py embeds the committed PNG as the layout underlay (fork: Place > Layout Underlay..., layout.json "underlay"),
placed by FRAME below, so it is run by hand only when this drawing changes. It reads nothing and changes no other file.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "tbh", "car-outline.png")
FRAME = (-3600.0, -1250.0, 4700.0, 2500.0)   # picture rect in car mm (left, top, width, height); 1 px = 1 mm
SS = 3                                        # drawn at 3x, then scaled down (smooth lines)

INK = (40, 55, 75, 255)
SOFT = (90, 110, 140, 255)
ZONE = (31, 95, 191, 255)

# under-body plan, driver side (y -), front to back, traced off DI-7 in car mm; the passenger side is its mirror
PINCHWELD = [(690, -330), (680, -560), (640, -630), (520, -660), (450, -693), (330, -720), (200, -742), (30, -757),
             (-150, -770), (-276, -775), (-337, -660), (-400, -668), (-460, -720), (-520, -751), (-640, -769),
             (-760, -755), (-880, -740), (-950, -711), (-1500, -708), (-2000, -703), (-2500, -690), (-2900, -678),
             (-3150, -665), (-3210, -460), (-3215, -240)]
HALF_W = 1745 / 2          # overall width, spec sheet
WHEELBASE = 2525
TRACK_F, TRACK_R = 1475, 1440
TYRE_D, TYRE_W = 596, 215  # 215/50R15: 381 + 2 x 107.5
FRONT, REAR = 690, -3215   # body ends on the under-body plan (bumper covers not drawn)
FRONT_COVER = 960.0       # bumper cover ends, approximate: 960 + 3470 = 4430 overall (spec sheet)
REAR_COVER = FRONT_COVER - 4430.0
FIREWALL = -400            # tree: firewall corners, RH fender exit, siren at x -400; pedal -430, bulkhead -480


def body_side():
    """the body's outer edge on the driver side (y -), front to back, body ends at the centreline"""
    return [(FRONT, -560), (FRONT - 60, -700), (FRONT - 200, -800), (300, -HALF_W + 10),
            (-300, -HALF_W), (-2900, -HALF_W), (-3120, -820), (REAR, -620), (REAR - 10, 0)]


def cover_side(front):
    """a bumper cover's outer edge on the driver side, from where it leaves the body to the centreline (approx.)"""
    if front:
        return [(FRONT - 200, -805), (FRONT + 60, -790), (FRONT_COVER - 90, -690), (FRONT_COVER - 20, -470),
                (FRONT_COVER, 0)]
    return [(-3020, -840), (REAR - 60, -800), (REAR_COVER + 70, -660), (REAR_COVER + 15, -420), (REAR_COVER, 0)]


def outline():
    """the whole car seen from above, covers included, as one closed polygon in car mm (for keeping drawn parts
    inside it)"""
    f, r = cover_side(True), cover_side(False)
    side = f[::-1][:-1] + [(x, y) for x, y in body_side()[3:6]] + r[1:]
    # front centre, driver side back, rear centre, passenger side forward
    poly = [(FRONT_COVER, 0)] + side[1:] + [(x, -y) for x, y in reversed(side[1:-1])]
    return poly


def main():
    from PIL import Image, ImageDraw, ImageFont

    x0, y0, fw, fh = FRAME
    img = Image.new("RGBA", (int(fw) * SS, int(fh) * SS), (255, 255, 255, 0))
    d = ImageDraw.Draw(img)

    def p(x, y):
        return ((x - x0) * SS, (y - y0) * SS)

    def line(pts, w, ink=INK, dash=None):
        pts = [p(*q) for q in pts]
        if not dash:
            d.line(pts, fill=ink, width=w * SS, joint="curve")
            return
        on, off = dash[0] * SS, dash[1] * SS
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            n = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
            t = 0.0
            while t < n:
                e = min(t + on, n)
                d.line([(ax + (bx - ax) * t / n, ay + (by - ay) * t / n), (ax + (bx - ax) * e / n, ay + (by - ay) * e / n)],
                       fill=ink, width=w * SS)
                t = e + off

    def box(xa, ya, xb, yb, w, ink=ZONE, dash=(30, 18), r=0):
        if r:
            d.rounded_rectangle([p(min(xa, xb), min(ya, yb)), p(max(xa, xb), max(ya, yb))], radius=r * SS, outline=ink,
                                width=w * SS)
        else:
            line([(xa, ya), (xb, ya), (xb, yb), (xa, yb), (xa, ya)], w, ink, dash)

    def text(x, y, s, size, ink=ZONE, anchor="mm"):
        d.text(p(x, y), s, fill=ink, font=ImageFont.load_default(size * SS), anchor=anchor)

    # body: overall width along the sides, the under-body plan's ends, rounded corners
    body = body_side()
    body = body + [(x, -y) for x, y in reversed(body[:-1])]
    body = [(FRONT + 5, 0)] + body + [(FRONT + 5, 0)]
    line(body, 9)
    # bumper covers (approximate): dashed
    for front in (True, False):
        c = cover_side(front)
        line(c + [(x, -y) for x, y in reversed(c[:-1])], 6, INK, dash=(40, 22))
    text(FRONT_COVER - 330, -930, "front bumper cover (approx.)", 40, SOFT)
    text(REAR_COVER + 260, -930, "rear bumper cover (approx.)", 40, SOFT)
    # floor pinchweld outline (under-body plan)
    pinch = PINCHWELD + [(x, -y) for x, y in reversed(PINCHWELD)]
    line(pinch, 4, SOFT)
    # centreline and axle lines
    line([(REAR - 120, 0), (FRONT + 120, 0)], 2, SOFT, dash=(60, 20))
    for ax, half in ((0, TRACK_F / 2), (-WHEELBASE, TRACK_R / 2)):
        line([(ax, -half - 160), (ax, half + 160)], 2, SOFT, dash=(60, 20))
        for s in (-1, 1):
            cy = s * half
            d.rounded_rectangle([p(ax - TYRE_D / 2, cy - TYRE_W / 2), p(ax + TYRE_D / 2, cy + TYRE_W / 2)], radius=40 * SS,
                                outline=INK, width=6 * SS, fill=(200, 205, 215, 255))
    text(0, TRACK_F / 2 + 215, "front axle", 44, SOFT)
    text(-WHEELBASE, TRACK_R / 2 + 215, "rear axle", 44, SOFT)
    text(-WHEELBASE / 2, TRACK_R / 2 + 215, "wheelbase 2525 mm", 44, SOFT)

    # zones (approximate, from the harness tree's car-mm spots)
    line([(FIREWALL, -720), (FIREWALL, 720)], 6, ZONE)
    text(FIREWALL + 35, -560, "FIREWALL", 48, ZONE, "lm")
    text(250, -330, "ENGINE BAY", 110)
    box(-900, -690, FIREWALL - 20, 690, 5)
    text(-660, 590, "DASH (approx.)", 52)
    # steering wheel, driver side
    d.rounded_rectangle([p(-990, -560), p(-930, -200)], radius=25 * SS, outline=ZONE, width=6 * SS)
    text(-960, -615, "steering wheel", 40)
    for s, name in ((-1, "DRIVER SEAT"), (1, "PASSENGER SEAT")):
        box(-1650, s * 140, -1120, s * 640, 5, r=70)
        text(-1385, s * 390, name, 52)
    box(-1600, -120, -900, 120, 4)
    text(-1250, 0, "console", 44)
    box(-2350, -660, -1780, 660, 5, r=90)
    text(-2065, 0, "REAR SEAT (approx.)", 52)
    line([(-2450, -700), (-2450, 700)], 4, ZONE, dash=(30, 18))
    text(-2840, 0, "TRUNK", 110)

    # title, scale bar
    text(x0 + 60, y0 + 50, "ST185 Celica All-Trac, top view, car mm. Front of the car RIGHT, driver side UP.", 50, INK, "lm")
    text(x0 + 60, y0 + 115, "Traced from the repair manual: under-body plan (body manual DI-7), sizes from the spec sheet "
         "(4430 x 1745 mm, wheelbase 2525, track 1475 / 1440, 215/50R15).", 40, SOFT, "lm")
    text(x0 + 60, y0 + 165, "Bumper covers dashed, approximate (overall length 4430 from the spec sheet; front / rear split estimated). Firewall, dash, seats, console and trunk are approximate zones.",
         40, SOFT, "lm")
    bx, by = REAR, y0 + fh - 70
    line([(bx, by), (bx + 1000, by)], 6, INK)
    for t in range(0, 1001, 250):
        line([(bx + t, by - 18), (bx + t, by + 18)], 4, INK)
    text(bx + 500, by - 45, "1000 mm", 40, INK)

    out = img.resize((int(fw), int(fh)), Image.LANCZOS).quantize(colors=64, method=Image.Quantize.FASTOCTREE)
    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    out.save(os.path.normpath(OUT), optimize=False)
    print("wrote %s (%d x %d px, 1 px = 1 mm, car mm rect %s)" % (os.path.normpath(OUT), out.width, out.height, FRAME))
    return 0


if __name__ == "__main__":
    sys.exit(main())
