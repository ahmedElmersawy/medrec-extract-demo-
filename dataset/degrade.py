"""'Scan' and 'phone photo' degradations. Each returns the degraded image plus the 3x3 matrix
mapping original page pixels -> output pixels, so truth boxes can follow the geometry."""

from __future__ import annotations

import random

import cv2
import numpy as np


def _jpeg(img: np.ndarray, quality: int) -> np.ndarray:
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    assert ok
    return cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)


def scan(rgb: np.ndarray, rng: random.Random, *, harsh: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Grey, rotated +-3 deg, noisy, slightly blurred, JPEG-compressed."""
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    h, w = gray.shape
    angle = rng.uniform(-3, 3)
    A = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    out = cv2.warpAffine(gray, A, (w, h), flags=cv2.INTER_LINEAR, borderValue=250)
    sigma = rng.uniform(0.8, 1.3) if harsh else rng.uniform(0.5, 0.9)
    out = cv2.GaussianBlur(out, (0, 0), sigma)
    nrng = np.random.default_rng(rng.randrange(2**32))
    noise = nrng.normal(0, 11 if harsh else 7, out.shape)
    out = np.clip(out.astype(np.float32) * rng.uniform(0.88, 0.97) + noise + rng.uniform(4, 14), 0, 255)
    specks = nrng.random(out.shape) < (0.0012 if harsh else 0.0005)
    out[specks] = nrng.integers(0, 90, int(specks.sum()))
    out = _jpeg(out.astype(np.uint8), rng.randint(45, 58) if harsh else rng.randint(60, 75))
    return out, np.vstack([A, [0, 0, 1]])


def _background(h: int, w: int, rng: random.Random) -> np.ndarray:
    base = np.array(rng.choice([(96, 72, 52), (120, 120, 118), (70, 60, 55), (150, 135, 110)]), np.float32)
    nrng = np.random.default_rng(rng.randrange(2**32))
    tex = cv2.GaussianBlur(nrng.normal(0, 18, (h, w)).astype(np.float32), (0, 0), 6)
    bg = base[None, None, :] + tex[..., None]
    return np.clip(bg, 0, 255)


def photo(rgb: np.ndarray, rng: random.Random, *, poor: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Perspective warp on a table, uneven light + shadow, motion blur, cropped margins, JPEG."""
    h, w = rgb.shape[:2]
    H, W = int(h * 1.22), int(w * 1.28)
    j = 0.085 if poor else 0.045
    ox, oy = (W - w) / 2, (H - h) / 2
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = np.float32(
        [[ox + rng.uniform(-j, j) * w, oy + rng.uniform(-j, j) * h] if k == 0 else
         [ox + w + rng.uniform(-j, j) * w, oy + rng.uniform(-j, j) * h] if k == 1 else
         [ox + w + rng.uniform(-j, j) * w, oy + h + rng.uniform(-j, j) * h] if k == 2 else
         [ox + rng.uniform(-j, j) * w, oy + h + rng.uniform(-j, j) * h] for k in range(4)]
    )
    M = cv2.getPerspectiveTransform(src, dst)
    page = cv2.warpPerspective(rgb.astype(np.float32), M, (W, H))
    mask = cv2.warpPerspective(np.ones((h, w), np.float32), M, (W, H))[..., None]
    img = page * mask + _background(H, W, rng) * (1 - mask)

    # uneven lighting: linear gradient in a random direction
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    theta = rng.uniform(0, 2 * np.pi)
    g = (np.cos(theta) * xx / W + np.sin(theta) * yy / H)
    g = (g - g.min()) / (g.max() - g.min() + 1e-6)
    lo = 0.55 if poor else 0.72
    img *= (lo + (1.05 - lo) * g)[..., None]

    # soft shadow (e.g. the phone/hand) over one region
    pts = np.int32([[rng.uniform(0, W), rng.uniform(0, H)] for _ in range(4)])
    sh = np.zeros((H, W), np.float32)
    cv2.fillConvexPoly(sh, cv2.convexHull(pts), 1.0)
    sh = cv2.GaussianBlur(sh, (0, 0), 45)
    img *= (1 - (0.5 if poor else 0.28) * sh)[..., None]

    # motion blur
    k = rng.randint(13, 17) if poor else rng.randint(3, 6)
    ker = np.zeros((k, k), np.float32)
    ker[k // 2, :] = 1.0 / k
    R = cv2.getRotationMatrix2D((k / 2 - 0.5, k / 2 - 0.5), rng.uniform(0, 180), 1.0)
    ker = cv2.warpAffine(ker, R, (k, k))
    ker /= ker.sum()
    img = cv2.filter2D(img, -1, ker)

    if poor:  # low contrast + sensor noise
        img = img * 0.6 + 70
        img += np.random.default_rng(rng.randrange(2**32)).normal(0, 9, img.shape)

    # crop: cut the table and a little of the page margin (values are well inside the margins)
    x0 = max(0, int(min(dst[:, 0]) + 0.015 * w)); x1 = min(W, int(max(dst[:, 0]) - 0.015 * w))
    y0 = max(0, int(min(dst[:, 1]) + 0.012 * h)); y1 = min(H, int(max(dst[:, 1]) - 0.012 * h))
    img = img[y0:y1, x0:x1]
    C = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], np.float64)

    # phone-like output size
    scale = 2400 / max(img.shape[:2])
    img = cv2.resize(np.clip(img, 0, 255).astype(np.uint8), None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    S = np.diag([scale, scale, 1.0])
    bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    bgr = _jpeg(bgr, rng.randint(55, 65) if poor else rng.randint(78, 88))
    return bgr, S @ C @ M.astype(np.float64)


def map_box(box: list[float], M: np.ndarray, src_wh: tuple[int, int], dst_wh: tuple[int, int]) -> list[float]:
    """Map a normalized [x0,y0,x1,y1] box through M; return the normalized axis-aligned box in the output."""
    sw, sh = src_wh
    dw, dh = dst_wh
    x0, y0, x1, y1 = box
    pts = np.float32([[[x0 * sw, y0 * sh]], [[x1 * sw, y0 * sh]], [[x1 * sw, y1 * sh]], [[x0 * sw, y1 * sh]]])
    out = cv2.perspectiveTransform(pts, M.astype(np.float64)).reshape(-1, 2)
    nx0, ny0 = out.min(0)
    nx1, ny1 = out.max(0)
    clip = lambda v: float(min(1.0, max(0.0, v)))  # noqa: E731
    return [clip(nx0 / dw), clip(ny0 / dh), clip(nx1 / dw), clip(ny1 / dh)]
