"""Added on 27 Dec, after the held-out gains were known: the paper's own compatibility score, Eqs. (26)-(27), on the drone conditions.
Nothing is tuned: 32 images per descriptor, d = tau = 1280 and floor 1e-6 as in the COCO study. No labels are used."""
import numpy as np, study as S
def main():
    S.M.initialize_imports(S.BASE); S.choose(); model = S.detector(); out = {}
    for s in S.SEEDS:
        D, R = {}, {}
        for c in S.NAMES:
            f = lambda key, cat: np.concatenate([v.double().numpy() for k, v in sorted(S.features(model, S.ORD[key, s][:32], c, S.CAT[cat]).items())], 1)
            D[c], R[c] = f("confirm_adapt", "confirm_adapt"), f("recovery_adapt", "confirm_recovery")
        def K(a, b, floor=1e-6):
            m, v, n, w = a.mean(0), np.maximum(a.var(0), floor), b.mean(0), np.maximum(b.var(0), floor)
            return float(np.exp(-.25*np.sum(v/w + w/v - 2 + (m-n)**2*(1/v + 1/w))/a.shape[1]))
        assert D["clean"].shape == (32, 1280); out[s] = {f"{a}|{c}": K(D[a], R[c]) for a in S.NAMES for c in S.NAMES}
        print(s, {c: max(S.NAMES, key=lambda a: out[s][f"{a}|{c}"]) for c in S.NAMES}, flush=True)
    S.write(S.RES/"hawk_score.json", out)
main()
