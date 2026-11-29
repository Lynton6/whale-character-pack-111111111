# -*- coding: utf-8 -*-
"""
鲸鱼娘配色生成器 —— 从插件自带的立绘批量生成配色变体。

用法（在 Windows 上）：
  1) 改下面的 PALETTES 表，加一行就多一个角色；
  2) 运行：
     & "C:\\Users\\dell\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe" 生成配色.py
  3) 生成的 PNG 会出现在本文件旁边；想直接用，把它们「导入」进挂件（菜单 → 角色 → 导入）
     或运行 install_roles.py 装进 $DSH_HOME/whale-roles。

参数说明
  hue       目标色相（0-360）。原图是 223° 的蓝。参考：0 红 / 30 棕 / 45 金 / 120 绿 /
            168 薄荷 / 200 青 / 250 靛 / 262 紫 / 300 品红
  sat       饱和度倍数（1 = 不变，<1 更灰，>1 更艳）
  sat_add   饱和度加减（吃土那种"灰扑扑"可再给 -0.02）
  gamma     明度曲线（<1 提亮，>1 压暗）
  contrast  对比度（1 = 不变）
  原理：只替换蓝色系像素的色相，白/近白（眼睛、高光、白肚皮）原样保留，
        几何与透明通道逐像素不变，所以挂件里的大小和点击范围完全一样。
"""
import os
import numpy as np
from PIL import Image

SRC = r"C:\Users\dell\.dsh\profiles\desktop\node_modules\dsh-whale-widget\assets\DSniang1.png"
OUT = os.path.dirname(os.path.abspath(__file__))
HUE_CENTER = 223.57
BLUE_LO, BLUE_HI = 195.0, 300.0

# 名字: (色相, 饱和倍数, 饱和加值, 明度gamma, 对比度)
PALETTES = {
    "摸鱼鲸": (168.0, 0.88, 0.02, 0.92, 0.96),
    "吃土鲸": (32.0, 0.40, -0.02, 1.10, 0.94),
    "深夜鲸": (262.0, 1.06, -0.02, 1.30, 1.02),
    # 想再加就照抄一行，例如：
    # "圣诞鲸": (355.0, 0.95, 0.00, 0.98, 1.00),
    # "樱花鲸": (330.0, 0.55, 0.04, 0.88, 0.96),
}


def rgb_to_hsv(rgb):
    r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    mx, mn = rgb.max(1), rgb.min(1)
    d = mx - mn
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0.0)
    h = np.zeros(len(rgb))
    nz = d > 1e-6
    i = nz & (mx == r); h[i] = ((g[i] - b[i]) / d[i]) % 6
    i = nz & (mx == g); h[i] = ((b[i] - r[i]) / d[i]) + 2
    i = nz & (mx == b); h[i] = ((r[i] - g[i]) / d[i]) + 4
    return h * 60.0, s, mx


def hsv_to_rgb(h, s, v):
    h = (h % 360.0) / 60.0
    i = np.floor(h).astype(int) % 6
    f = h - np.floor(h)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    out = np.empty((len(h), 3))
    for k, (a, b, c) in enumerate([(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]):
        m = i == k
        out[m, 0], out[m, 1], out[m, 2] = a[m], b[m], c[m]
    return out


def recolor(arr, hue, smul=1.0, sadd=0.0, gamma=1.0, contrast=1.0, spread=0.9):
    flat = arr.reshape(-1, 4)
    alpha, rgb = flat[:, 3], flat[:, :3]
    h, s, v = rgb_to_hsv(rgb)
    weight = ((h >= BLUE_LO) & (h <= BLUE_HI)) * np.clip((s - 0.05) / 0.07, 0, 1) * np.clip(alpha / 0.5, 0, 1)
    nh = h + (hue + (h - HUE_CENTER) * spread - h) * weight
    ns = np.clip(s * (1 + (smul - 1) * weight) + sadd * weight, 0, 1)
    nv = np.clip((np.power(np.clip(v, 0, 1), gamma) - 0.5) * contrast + 0.5, 0, 1)
    flat[:, :3] = np.clip(hsv_to_rgb(nh, ns, v + (nv - v) * weight), 0, 1)
    return arr


base = np.asarray(Image.open(SRC).convert("RGBA")).astype(np.float32) / 255.0
for name, (hue, smul, sadd, gamma, contrast) in PALETTES.items():
    arr = recolor(base.copy(), hue, smul, sadd, gamma, contrast)
    p = os.path.join(OUT, name + ".png")
    Image.fromarray((np.clip(arr, 0, 1) * 255).round().astype(np.uint8), "RGBA").save(p, "PNG", optimize=True)
    print("生成", p)