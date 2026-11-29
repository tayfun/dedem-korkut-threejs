"""Metrik iğne deliği kamera. Dünya: +X sağ, +Y ileri, +Z yukarı, metre. Düzlemler UV'de boyanır, homografiyle ekrana serilir."""
import numpy as np, cv2

F = np.float32


class Camera3D:
    def __init__(self, eye, target, fov, w, h):
        self.eye = np.asarray(eye, np.float64); self.w, self.h = w, h
        fwd = np.asarray(target, np.float64) - self.eye; fwd /= np.linalg.norm(fwd)
        right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
        down = np.cross(fwd, right)
        self.R = np.stack([right, down, fwd])
        f = (h / 2) / np.tan(np.radians(fov) / 2)
        self.K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.0]]); self.f = f

    def project(self, P):
        """(n,3) dünya → (n,2) ekran ve kamera derinliği."""
        c = (np.atleast_2d(np.asarray(P, np.float64)) - self.eye) @ self.R.T
        z = c[:, 2]
        s = c @ self.K.T
        return s[:, :2] / np.where(np.abs(z) < 1e-6, 1e-6, z)[:, None], z

    def scale(self, P):
        """O noktada bir metrenin ekrandaki piksel karşılığı."""
        return self.f / self.project(P)[1][0]

    def H_plane(self, p0, e1, e2):
        """Düzlem (u, v metre) → ekran homografisi; düzlemin tabanından kurulur."""
        p0, e1, e2 = (np.asarray(v, np.float64) for v in (p0, e1, e2))
        return self.K @ np.stack([self.R @ e1, self.R @ e2, self.R @ (p0 - self.eye)], 1)

    def warp_plane(self, tex, p0, e1, e2, ppm, fog=None):
        """UV dokusunu (RGBA, önceden çarpılmış; ppm piksel/metre) ekrana serer. Merceğin ardına düşen yerler maskelenir.
        fog = (renk, başlangıç, yoğunluk): ışın uzaklığına göre üstel sis."""
        H = self.H_plane(p0, e1, e2)
        Hi = np.linalg.inv(H @ np.diag([1 / ppm, 1 / ppm, 1.0]))
        if not hasattr(self, '_g'): self._g = np.mgrid[0:self.h, 0:self.w].astype(F)
        ys, xs = self._g; Hi = Hi / np.abs(Hi).max()
        d = Hi[2, 0] * xs + Hi[2, 1] * ys + Hi[2, 2]
        d = np.where(np.abs(d) < 1e-12, 1e-12, d)
        u = (Hi[0, 0] * xs + Hi[0, 1] * ys + Hi[0, 2]) / d; v = (Hi[1, 0] * xs + Hi[1, 1] * ys + Hi[1, 2]) / d
        zc = (H[2, 0] * u / ppm + H[2, 1] * v / ppm + H[2, 2]).astype(F)
        if not ((u > -2) & (u < tex.shape[1] + 2) & (v > -2) & (v < tex.shape[0] + 2) & (zc > 0.05)).any(): return np.zeros((self.h, self.w, 4), F)
        out = cv2.remap(tex, u.astype(F), v.astype(F), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        out = np.clip(out, 0, 1)
        ok = (zc > 0.05).astype(F)
        out = out * ok[..., None]
        if fog is not None:
            col, start, dens = fog
            P = np.asarray(p0)[None, None] + (u / ppm)[..., None] * np.asarray(e1) + (v / ppm)[..., None] * np.asarray(e2)
            dist = np.linalg.norm(P - self.eye, axis=-1)
            k = (1 - np.exp(-np.maximum(0, dist - start) * dens)).astype(F)[..., None]
            out[..., :3] = out[..., :3] * (1 - k) + col * k * out[..., 3:4]
        return out
