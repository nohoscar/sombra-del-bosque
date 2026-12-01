"""Hoja de prueba de personajes: python test_figuras.py -> out/figuras.png"""
import os
import numpy as np
import cv2
import engine as E
import figures as F

f = E.vgrad((14, 18, 36), (40, 50, 78)).astype(np.float32)
E.glow(f, 780, 300, 330, (200, 190, 150), 0.6)
f[420:] = E.vgrad((22, 26, 36), (8, 9, 14), E.W, E.H - 420)
F.alex_back(f, 140, 470, 1.9, 0.3)
F.alex_back(f, 300, 470, 1.9, 0.0, walk=False)
F.person_side(f, 470, 470, 1.9, 1, F.ALEX, t=0.4, walk=True)
F.person_side(f, 640, 470, 1.9, -1, F.ALEX, t=0.0, arm_front=(0.9, 0.5))
F.person_side(f, 820, 470, 1.35, -1, F.TOMMY, t=0.0, arm_front=(-0.6, -0.4), cap=True)
F.person_side(f, 930, 470, 1.35, 1, F.TOMMY, t=0.3, walk=True, cap=True)
img = E.finish(f, 0, bars=False, grain=0.02)
cv2.imwrite(os.path.join(os.path.dirname(__file__), "out", "figuras.png"), img[:, :, ::-1])
print("ok")
