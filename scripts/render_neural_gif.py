"""Render a looping 3D-projected neural core animated GIF for GitHub README."""

from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets" / "neural-core.gif"
W, H = 720, 260
FRAMES = 48

# Golden ratio icosahedron vertices & edges
PHI = (1 + math.sqrt(5)) / 2
RAW_VERTS = [
    (-1, PHI, 0), (1, PHI, 0), (-1, -PHI, 0), (1, -PHI, 0),
    (0, -1, PHI), (0, 1, PHI), (0, -1, -PHI), (0, 1, -PHI),
    (PHI, 0, -1), (PHI, 0, 1), (-PHI, 0, -1), (-PHI, 0, 1),
]
VERTS = []
for x, y, z in RAW_VERTS:
    n = math.sqrt(x * x + y * y + z * z)
    VERTS.append((x / n, y / n, z / n))

EDGES = []
for i in range(len(VERTS)):
    for j in range(i + 1, len(VERTS)):
        dx = VERTS[i][0] - VERTS[j][0]
        dy = VERTS[i][1] - VERTS[j][1]
        dz = VERTS[i][2] - VERTS[j][2]
        if math.sqrt(dx * dx + dy * dy + dz * dz) < 1.15:
            EDGES.append((i, j))


def rotate(p: tuple[float, float, float], ax: float, ay: float, az: float) -> tuple[float, float, float]:
    x, y, z = p
    cy, sy = math.cos(ay), math.sin(ay)
    x, z = x * cy + z * sy, -x * sy + z * cy
    cx, sx = math.cos(ax), math.sin(ax)
    y, z = y * cx - z * sx, y * sx + z * cx
    cz, sz = math.cos(az), math.sin(az)
    x, y = x * cz - y * sz, x * sz + y * cz
    return x, y, z


def project(p: tuple[float, float, float], cx: float, cy: float, scale: float) -> tuple[float, float, float]:
    x, y, z = p
    d = 4.2 / (4.2 - z)
    return cx + x * scale * d, cy + y * scale * d, z


def render() -> None:
    images: list[Image.Image] = []
    cx, cy = W * 0.5, H * 0.5

    for f in range(FRAMES):
        t = (f / FRAMES) * 2 * math.pi
        img = Image.new("RGB", (W, H), (4, 5, 8))
        draw = ImageDraw.Draw(img)

        # Subtle architectural grid
        for gx in range(0, W, 36):
            draw.line([(gx, 0), (gx, H)], fill=(12, 16, 26), width=1)
        for gy in range(0, H, 36):
            draw.line([(0, gy), (W, gy)], fill=(12, 16, 26), width=1)

        # Outer orbital rings (3D projected ellipses)
        for ring_idx, (tilt_x, tilt_z, col, rad) in enumerate([
            (0.95, 0.35, (34, 211, 238), 108),
            (-0.85, -0.55, (79, 70, 229), 126),
        ]):
            pts = []
            for k in range(65):
                ang = (k / 64) * 2 * math.pi
                rx, ry, rz = math.cos(ang), math.sin(ang), 0.0
                rp = rotate((rx, ry, rz), tilt_x, t * (1 if ring_idx == 0 else -1), tilt_z)
                px, py, _ = project(rp, cx, cy, rad)
                pts.append((px, py))
            draw.line(pts, fill=col, width=1)

        # Rotating icosahedral neural core
        r_verts = [rotate(v, 0.45 + 0.2 * math.sin(t), t, 0.2) for v in VERTS]
        p_verts = [project(v, cx, cy, 74) for v in r_verts]

        # Depth-sort edges
        sorted_edges = sorted(
            EDGES,
            key=lambda e: (p_verts[e[0]][2] + p_verts[e[1]][2]) * 0.5,
        )
        for i, j in sorted_edges:
            x1, y1, z1 = p_verts[i]
            x2, y2, z2 = p_verts[j]
            depth = ((z1 + z2) * 0.5 + 1.0) * 0.5
            r = int(30 + 25 * depth)
            g = int(75 + 135 * depth)
            b = int(140 + 100 * depth)
            draw.line([(x1, y1), (x2, y2)], fill=(r, g, b), width=2 if depth > 0.55 else 1)

        # Depth-sorted nodes
        for x, y, z in sorted(p_verts, key=lambda v: v[2]):
            depth = (z + 1.0) * 0.5
            rad = 3 + int(depth * 2.5)
            col = (34, 211, 238) if depth > 0.55 else (99, 102, 241)
            draw.ellipse([x - rad, y - rad, x + rad, y + rad], fill=col)

        # Subtle HUD corners
        draw.rectangle([1, 1, W - 2, H - 2], outline=(24, 30, 44), width=1)
        draw.text((20, 16), "DEEPCIPHER // NEURAL TOPOLOGY RENDER", fill=(138, 148, 166))
        draw.text((20, H - 26), "INTERACTIVE WEBGL EXPERIENCE -> deepakparagi.github.io/deepcipher-portfolio", fill=(34, 211, 238))

        images.append(img.convert("P", palette=Image.ADAPTIVE, colors=64))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    images[0].save(
        OUT,
        save_all=True,
        append_images=images[1:],
        duration=55,
        loop=0,
        optimize=True,
    )
    print(f"Rendered {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    render()
