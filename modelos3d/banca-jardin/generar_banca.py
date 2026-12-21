"""Genera banca_jardin.obj / .mtl / madera.png (banca de jardín de hierro fundido con listones de madera).

Unidades: centímetros. Eje Y hacia arriba, Z hacia el frente, origen al centro del piso.
Uso: python3 generar_banca.py   (requiere numpy y Pillow)
"""
import os
import numpy as np
from PIL import Image

OUT = os.path.dirname(os.path.abspath(__file__))
X = np.array([1.0, 0, 0])


# ---------------------------------------------------------------- curvas 2D (z, y)
def catmull(points, samples=10):
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, samples, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(p[-2])
    return np.array(out)


def spiral_from(path, r0, turns, side, shrink=0.75, steps=60):
    """Continúa la curva con una voluta: side=+1 gira a la izquierda, -1 a la derecha."""
    end, prev = path[-1], path[-2]
    t = (end - prev) / np.linalg.norm(end - prev)
    n = np.array([-t[1], t[0]]) * side
    c = end + n * r0
    a0 = np.arctan2(*(end - c)[::-1])
    total = turns * 2 * np.pi
    pts = []
    for k in range(1, steps + 1):
        f = k / steps
        a = a0 + side * total * f
        r = r0 * (1 - shrink * f)
        pts.append(c + r * np.array([np.cos(a), np.sin(a)]))
    return np.vstack([path, pts])


def arclen(path):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    return d


# ---------------------------------------------------------------- malla
class Mesh:
    def __init__(self):
        self.v, self.vt, self.vn = [], [], []
        self.objects = []  # (nombre, material, [caras])

    def sweep(self, name, mat, pts3, side_axis, a, b, expo=4.0, seg=16, uv_scale=None, caps=True):
        pts3 = np.asarray(pts3, float)
        # quitar puntos duplicados
        keep = [0] + [i for i in range(1, len(pts3)) if np.linalg.norm(pts3[i] - pts3[i - 1]) > 1e-6]
        pts3 = pts3[keep]
        n = len(pts3)
        tang = np.gradient(pts3, axis=0)
        tang /= np.linalg.norm(tang, axis=1)[:, None]
        L = arclen(pts3)
        ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
        c, s = np.cos(ang), np.sin(ang)
        e = 2.0 / expo
        px = a * np.sign(c) * np.abs(c) ** e
        py = b * np.sign(s) * np.abs(s) ** e
        nx = np.sign(c) * np.abs(c) ** (2 - e) / a
        ny = np.sign(s) * np.abs(s) ** (2 - e) / b
        nl = np.hypot(nx, ny); nx /= nl; ny /= nl
        perim = np.r_[0, np.cumsum(np.hypot(np.diff(np.r_[px, px[0]]), np.diff(np.r_[py, py[0]])))]
        base_v, base_t, base_n = len(self.v), len(self.vt), len(self.vn)
        frames = []
        for i in range(n):
            t = tang[i]
            u = side_axis - np.dot(side_axis, t) * t
            u /= np.linalg.norm(u)
            w = np.cross(t, u)
            frames.append((u, w))
            for j in range(seg):
                self.v.append(pts3[i] + px[j] * u + py[j] * w)
                self.vn.append(nx[j] * u + ny[j] * w)
        us = uv_scale or (L[-1] if L[-1] > 0 else 1)
        for i in range(n):
            for j in range(seg + 1):
                self.vt.append((L[i] / us, perim[j] / perim[-1]))
        faces = []
        for i in range(n - 1):
            for j in range(seg):
                j2 = (j + 1) % seg
                a0, a1 = base_v + i * seg + j, base_v + i * seg + j2
                b0, b1 = base_v + (i + 1) * seg + j, base_v + (i + 1) * seg + j2
                ta0, ta1 = base_t + i * (seg + 1) + j, base_t + i * (seg + 1) + j + 1
                tb0, tb1 = base_t + (i + 1) * (seg + 1) + j, base_t + (i + 1) * (seg + 1) + j + 1
                faces.append(((a0, ta0, a0 - base_v + base_n), (b0, tb0, b0 - base_v + base_n), (b1, tb1, b1 - base_v + base_n)))
                faces.append(((a0, ta0, a0 - base_v + base_n), (b1, tb1, b1 - base_v + base_n), (a1, ta1, a1 - base_v + base_n)))
        if caps:
            for idx, sign in ((0, -1), (n - 1, 1)):
                u, w = frames[idx]
                cv = len(self.v); self.v.append(pts3[idx])
                cn = len(self.vn); self.vn.append(tang[idx] * sign)
                ct = len(self.vt); self.vt.append((0.5, 0.5))
                ring0 = base_v + idx * seg
                for j in range(seg):
                    j2 = (j + 1) % seg
                    self.vt.append((0.5 + 0.5 * c[j], 0.5 + 0.5 * s[j]))
                tring = ct + 1
                for j in range(seg):
                    j2 = (j + 1) % seg
                    v1, v2 = ring0 + j, ring0 + j2
                    t1, t2 = tring + j, tring + j2
                    tri = [(cv, ct, cn), (v1, t1, cn), (v2, t2, cn)]
                    if sign < 0:
                        tri = [tri[0], tri[2], tri[1]]
                    faces.append(tuple(tri))
        self.objects.append((name, mat, faces))

    def fix_winding(self):
        """Asegura que cada triángulo mire hacia su normal (para culling correcto)."""
        V, N = np.array(self.v), np.array(self.vn)
        for k, (name, mat, faces) in enumerate(self.objects):
            fixed = []
            for f in faces:
                p = [V[x[0]] for x in f]
                fn = np.cross(p[1] - p[0], p[2] - p[0])
                avg = sum(N[x[2]] for x in f)
                fixed.append(f if np.dot(fn, avg) >= 0 else (f[0], f[2], f[1]))
            self.objects[k] = (name, mat, fixed)

    def write(self, path, mtl):
        with open(path, "w", newline="\n") as fh:
            fh.write("# Banca de jardin - hierro fundido y madera\n# Unidades: cm, Y arriba\n")
            fh.write(f"mtllib {mtl}\n")
            for p in self.v:
                fh.write("v %.4f %.4f %.4f\n" % tuple(p))
            for t in self.vt:
                fh.write("vt %.5f %.5f\n" % tuple(t))
            for nn in self.vn:
                fh.write("vn %.5f %.5f %.5f\n" % tuple(nn / (np.linalg.norm(nn) or 1)))
            for name, mat, faces in self.objects:
                fh.write(f"o {name}\ng {name}\nusemtl {mat}\ns 1\n")
                for f in faces:
                    fh.write("f " + " ".join(f"{a+1}/{b+1}/{c+1}" for a, b, c in f) + "\n")


# ---------------------------------------------------------------- diseño de la banca
FRAME_X = 58.0           # posición de los costados
IRON_A, IRON_B = 2.0, 1.6  # semiespesor (eje X) y semialto del perfil de hierro


def side_profiles():
    """Curvas del costado de hierro en el plano (z, y)."""
    # Riel asiento-respaldo: de arriba (respaldo) hacia el frente
    rail_ctrl = [(-31, 86), (-29, 82), (-26, 74), (-23, 64), (-20, 55), (-16, 48), (-10, 44.5),
                 (0, 45), (12, 45.6), (22, 45.2), (29, 44)]
    rail = catmull(rail_ctrl, 12)
    # voluta superior (gira hacia atrás)
    top = spiral_from(rail[::-1], 3.6, 1.15, side=+1)       # recorrida hacia arriba
    rail_full = spiral_from(top[::-1], 3.0, 1.1, side=-1)   # voluta delantera hacia abajo
    seat_rail = rail  # para colocar listones

    curves = [("riel", rail_full)]
    # Brazo
    arm = catmull([(-23.5, 63), (-17, 61.5), (-7, 59), (4, 59.5), (14, 62.5), (22, 63.5), (28, 60), (29.5, 54), (27.5, 50)], 10)
    curves.append(("brazo", spiral_from(arm, 2.6, 1.1, side=-1)))
    # Voluta decorativa bajo el brazo
    deco = catmull([(-2, 59.3), (-1, 55), (3, 51.5), (8, 51)], 6)
    curves.append(("voluta_brazo", spiral_from(deco, 3.2, 1.0, side=+1)))
    # Patas en X
    curves.append(("pata_delantera", catmull([(-7, 44.8), (3, 36), (11, 26), (15, 16), (19, 6), (24, 2.2), (31, 1.6)], 10)))
    curves.append(("pata_trasera", catmull([(9, 45.2), (-2, 36), (-10, 26), (-14, 16), (-18, 6), (-23, 2.2), (-30, 1.6)], 10)))
    # Pequeña voluta en la esquina trasera del asiento
    d2 = catmull([(-19, 52), (-23, 50), (-25, 47)], 5)
    curves.append(("voluta_trasera", spiral_from(d2, 1.8, 1.0, side=+1)))
    # Voluta bajo el asiento, al frente
    d3 = catmull([(20, 45), (22, 41), (25, 39.5)], 5)
    curves.append(("voluta_frontal", spiral_from(d3, 1.7, 1.0, side=+1)))
    return curves, seat_rail


def to3(path2, x):
    return np.column_stack([np.full(len(path2), x), path2[:, 1], path2[:, 0]])


def build():
    m = Mesh()
    curves, rail = side_profiles()
    for sx, lado in ((-FRAME_X, "izq"), (FRAME_X, "der")):
        for nm, cv in curves:
            m.sweep(f"hierro_{lado}_{nm}", "HierroNegro", to3(cv, sx), X, IRON_A, IRON_B, seg=14)
        # zapatas
        for zf in (31, -30):
            foot = np.array([(zf - 3.5, 0.75), (zf + 3.5, 0.75)])
            if zf < 0:
                foot = foot[::-1]
            m.sweep(f"hierro_{lado}_pie{'D' if zf > 0 else 'T'}", "HierroNegro",
                    to3(np.array([(zf - 3.5, 0.9), (zf, 0.9), (zf + 3.5, 0.9)]), sx), X, 2.4, 0.9, seg=12)
    # soporte central (fleje detrás de los listones)
    m.sweep("hierro_soporte_central", "HierroNegro", to3(rail, 0.0), X, 1.2, 0.9, seg=12)
    # travesaño inferior entre patas
    m.sweep("hierro_travesano", "HierroNegro", np.array([[-FRAME_X, 26, 0.5], [0, 26, 0.5], [FRAME_X, 26, 0.5]]),
            np.array([0, 0, 1.0]), 1.0, 1.0, expo=2.0, seg=12)

    # Listones de madera sobre el riel
    L = arclen(rail)
    tang = np.gradient(rail, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None]
    nrm = np.column_stack([-tang[:, 1], tang[:, 0]])  # lado del usuario
    nrm *= -1  # rail va de arriba hacia el frente: girar para apuntar hacia el asiento
    # verificar orientación con un punto del asiento
    mid = np.argmin(np.abs(rail[:, 0] - 5))
    if nrm[mid][1] < 0:
        nrm *= -1
    pitch, width, thick = 5.6, 4.6, 2.2
    s_front = L[np.argmin(np.abs(rail[:, 0] - 26))]
    seat = [s_front - k * pitch for k in range(7)]
    s_back_top = L[np.argmin(np.abs(rail[:, 1] - 82) + (rail[:, 0] > 0) * 1e3)]
    back = [s_back_top + k * pitch for k in range(7)]
    for k, s in enumerate(sorted(set([round(v, 3) for v in seat + back]))):
        p = np.array([np.interp(s, L, rail[:, 0]), np.interp(s, L, rail[:, 1])])
        t = np.array([np.interp(s, L, tang[:, 0]), np.interp(s, L, tang[:, 1])]); t /= np.linalg.norm(t)
        nn = np.array([np.interp(s, L, nrm[:, 0]), np.interp(s, L, nrm[:, 1])]); nn /= np.linalg.norm(nn)
        c2 = p + nn * (IRON_B + thick / 2 + 0.05)
        xs = np.linspace(-61.5, 61.5, 5)
        pts = np.column_stack([xs, np.full(5, c2[1]), np.full(5, c2[0])])
        side = np.array([0, t[1], t[0]])
        m.sweep(f"madera_liston_{k+1:02d}", "Madera", pts, side, width / 2, thick / 2,
                expo=6.0, seg=20, uv_scale=123.0)
    m.fix_winding()
    return m


def wood_texture(path, w=1024, h=256, seed=7):
    rng = np.random.default_rng(seed)
    y = np.linspace(0, 1, h)[:, None]
    x = np.linspace(0, 1, w)[None, :]
    warp = np.zeros((h, w))
    for f, amp in ((2, 0.06), (5, 0.025), (13, 0.01)):
        ph = rng.uniform(0, 6.28, 2)
        warp += amp * np.sin(2 * np.pi * f * x + ph[0]) * np.cos(2 * np.pi * f * 0.5 * y + ph[1])
    rings = 0.5 + 0.5 * np.sin(2 * np.pi * (y + warp) * 18)
    fine = rng.normal(0, 1, (h, 1)) * np.ones((1, w))
    fine = np.clip(0.5 + 0.12 * fine, 0, 1)
    noise = rng.normal(0, 0.04, (h, w))
    t = np.clip(0.55 * rings ** 3 + 0.3 * fine + noise, 0, 1)
    light = np.array([228, 152, 96]); dark = np.array([150, 86, 44])
    img = light[None, None, :] * (1 - t[..., None]) + dark[None, None, :] * t[..., None]
    Image.fromarray(img.clip(0, 255).astype(np.uint8)).save(path)


def main():
    mesh = build()
    mesh.write(os.path.join(OUT, "banca_jardin.obj"), "banca_jardin.mtl")
    with open(os.path.join(OUT, "banca_jardin.mtl"), "w", newline="\n") as fh:
        fh.write("""# Materiales de la banca
newmtl HierroNegro
Ka 0.000 0.000 0.000
Kd 0.030 0.032 0.035
Ks 0.350 0.350 0.350
Ns 120.0
d 1.0
illum 2

newmtl Madera
Ka 0.000 0.000 0.000
Kd 1.000 0.800 0.600
Ks 0.120 0.100 0.080
Ns 40.0
d 1.0
illum 2
map_Kd madera.png
""")
    wood_texture(os.path.join(OUT, "madera.png"))
    nf = sum(len(f) for _, _, f in mesh.objects)
    print(f"vertices={len(mesh.v)} triangulos={nf} objetos={len(mesh.objects)}")


if __name__ == "__main__":
    main()
