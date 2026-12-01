"""Офлайн: тихий журнал «довше тримати СВІНГ»."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office_td import shadow_hold as SH
n = 480
# ціна повільно росте: на 10-й добі +1,5R, далі до цілі не доходить, на 14-й +2R; продовження — до 20-ї доби +3R
C = [100 + 3.0 * i / 480 * 1.0 for i in range(n)]; H = [c + 0.05 for c in C]; L = [c - 0.05 for c in C]
r = SH.results(H, L, C, 100.0, 99.0, 110.0)
assert abs(r["r10"] - (C[239] - 100)) < 1e-9 and abs(r["r14"] - (C[335] - 100)) < 1e-9 and abs(r["r10x"] - (C[479] - 100)) < 1e-9, r
L2 = list(L); L2[300] = 99.4                                  # після 10-ї доби провал нижче +0,5R → продовження закрито на +0,5R
assert abs(SH.results(H, L2, C, 100.0, 99.0, 110.0)["r10x"] - 0.5) < 1e-9
L3 = list(L); L3[10] = 98.9                                   # стоп на початку → усі три однакові
r3 = SH.results(H, L3, C, 100.0, 99.0, 110.0); assert r3["r10"] == r3["r14"] == r3["r10x"] == -1.0
assert SH.results(H[:100], L[:100], C[:100], 100.0, 99.0, 110.0) is None
print("OK test_shadow_hold")
