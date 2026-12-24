"""The body under the clothes, from its bones out: a trunk of three masses on a bent spine, and limbs whose muscles
start and end where they do on a person. Clothes are laid over this, so the shoulder, the chest, the elbow, the knee and
the calf show through them. In the rig's own units, arms out along x."""
import numpy as np

import base_v4 as b
import sdf_v3 as s
from sdf_v3 import A, F


class Human:
    """The party's proportions (rig: hip 1.138, knee 0.645, ankle 0.155; shoulder 0.278 out at 1.815, elbow 0.639, wrist 0.969)."""
    HIP, KNEE, ANKLE, SH, EL, WR, ZA = 1.138, 0.645, 0.155, 0.278, 0.639, 0.969, 1.815

    def __init__(self, wide=1.0, deep=1.0, limb=1.0, belly=0.0):
        self.w, self.d, self.k, self.belly = wide, deep, limb, belly

    def trunk(self, P0):
        w, dp = self.w, self.d
        P = b.mirror(P0)
        e = lambda c, r: s.ell(P, (c[0] * w, c[1], c[2]), (r[0] * w, r[1] * dp, r[2]))             # noqa: E731
        d = e((0, 0.006, 1.640), (0.196, 0.140, 0.225))                                       # ribs
        d = s.smin(d, e((0.088, -0.078, 1.700), (0.100, 0.066, 0.076)), 0.055)                   # chest
        d = s.smin(d, e((0.150, 0.050, 1.600), (0.066, 0.092, 0.165)), 0.060)                    # the broad muscle of the back
        d = s.smin(d, e((0.085, 0.080, 1.755), (0.090, 0.066, 0.105)), 0.060)                    # shoulder blade
        d = s.smin(d, e((0, -0.004, 1.345), (0.160, 0.120 + self.belly, 0.200)), 0.090)          # waist
        d = s.smin(d, e((0, 0.010, 1.150), (0.186, 0.134, 0.115)), 0.080)                        # pelvis
        d = s.smin(d, e((0.088, 0.078, 1.080), (0.096, 0.088, 0.105)), 0.060)                    # seat
        d = s.smin(d, s.cone(P, (0.045, 0.045, 1.925), (0.215 * w, 0.016, 1.862), 0.052, 0.040), 0.060)       # from neck to shoulder
        d = s.smin(d, s.cone(P, (0.034, -0.066, 1.862), (0.225 * w, -0.030, 1.876), 0.006, 0.012), 0.045)      # collarbone
        d = s.smin(d, e((0.250, 0.002, 1.812), (0.080, 0.078, 0.080)), 0.060)                    # shoulder cap
        d = d + 0.010 * np.exp(-(P[:, 0] / 0.022) ** 2) * s.step(0.02, 0.10, P[:, 1]) * s.step(1.20, 1.35, P[:, 2])   # the spine's furrow
        return s.smin(d, s.cone(P, (0, 0.044, 1.840), (0, 0.038, 2.000), 0.092, 0.086), 0.050)

    def arm(self, P0):
        k = self.k
        P = b.mirror(P0)
        z = self.ZA
        x0, x1, x2 = self.SH, self.EL, self.WR
        X = lambda t: x0 + (x1 - x0) * t                                                          # noqa: E731
        Y = lambda t: x1 + (x2 - x1) * t                                                         # noqa: E731
        d, _ = s.tube(P, [(X(-0.10), 0, z), (X(0.35), 0.004, z), (X(0.75), 0.010, z), (X(1.0), 0.014, z), (Y(0.25), 0.008, z), (Y(0.65), 0.002, z), (Y(1.12), 0, z)],
                      A(0.074, 0.062, 0.050, 0.046, 0.052, 0.042, 0.033) * k, 26)
        d = s.smin(d, s.ell(P, (X(0.12), 0.000, z + 0.018), A(0.115, 0.074, 0.066) * k), 0.030)        # shoulder cap runs to a point on the outer arm
        d = s.smin(d, s.ell(P, (X(0.50), -0.026, z + 0.002), A(0.120, 0.044, 0.050) * k), 0.030)       # biceps, in front
        d = s.smin(d, s.ell(P, (X(0.42), 0.034, z - 0.006), A(0.130, 0.040, 0.052) * k), 0.030)        # triceps, behind
        d = s.smin(d, s.ell(P, (X(1.0) + 0.004, 0.052, z), A(0.026, 0.018, 0.020) * k), 0.022)          # the elbow's point
        d = s.smin(d, s.ell(P, (Y(0.24), -0.010, z + 0.022), A(0.100, 0.046, 0.034) * k), 0.028)       # forearm: thumb side up, toward the elbow
        d = s.smin(d, s.ell(P, (Y(0.30), 0.018, z - 0.020), A(0.110, 0.038, 0.034) * k), 0.028)
        return s.smin(d, s.ell(P, (Y(0.98), 0.026, z + 0.012), A(0.017, 0.013, 0.014) * k), 0.016)       # the bump on the outer wrist

    def leg(self, P0):
        k = self.k
        P = b.mirror(P0)
        x, h, n, a = 0.141, self.HIP, self.KNEE, self.ANKLE
        T = lambda t: h + (n - h) * t                                                            # noqa: E731
        C = lambda t: n + (a - n) * t                                                            # noqa: E731
        d, _ = s.tube(P, [(x - 0.024, 0.004, T(0.10)), (x - 0.004, -0.004, T(0.45)), (x, -0.006, T(0.80)), (x, -0.010, n), (x + 0.002, 0.002, C(0.16)), (x + 0.004, 0.018, C(0.36)), (x, 0.022, C(0.66)), (x, 0.024, C(1.0))],
                      A(0.118, 0.098, 0.074, 0.066, 0.060, 0.064, 0.048, 0.040) * k, 30)
        d = s.smin(d, s.ell(P, (x + 0.012, -0.052, T(0.48)), A(0.064, 0.056, 0.175) * k), 0.040)       # front of the thigh
        d = s.smin(d, s.ell(P, (x + 0.046, -0.010, T(0.40)), A(0.046, 0.066, 0.170) * k), 0.040)       # its outer side
        d = s.smin(d, s.ell(P, (x - 0.050, 0.000, T(0.26)), A(0.050, 0.070, 0.110) * k), 0.040)        # its inner side, high
        d = s.smin(d, s.ell(P, (x, -0.066, n + 0.004), A(0.034, 0.022, 0.040) * k), 0.026)              # kneecap
        d = s.smin(d, s.ell(P, (x - 0.024, 0.056, C(0.34)), A(0.038, 0.038, 0.100) * k), 0.030)        # calf: the inner head lower and fuller
        d = s.smin(d, s.ell(P, (x + 0.026, 0.052, C(0.29)), A(0.036, 0.036, 0.090) * k), 0.030)
        d = s.smin(d, s.cone(P, (x + 0.002, -0.050, C(0.14)), (x + 0.002, -0.014, C(0.90)), 0.016, 0.012), 0.030)     # shin
        d = s.smin(d, s.ell(P, (x - 0.036, 0.022, a + 0.012), A(0.014, 0.018, 0.018) * k), 0.014)       # ankle bones: the inner one higher
        return s.smin(d, s.ell(P, (x + 0.036, 0.028, a - 0.006), A(0.014, 0.018, 0.018) * k), 0.014)

    def all(self, P):
        return s.smin(s.smin(self.trunk(P), self.arm(P), 0.050), self.leg(P), 0.050)
