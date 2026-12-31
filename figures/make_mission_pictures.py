"""Draw the banner, the animation and the preview picture from one real run of the simulator.

    python figures/make_mission_pictures.py            banner, animation and preview picture
    python figures/make_mission_pictures.py banner     only this one (banner, movie or preview)

The run is one of the stored test missions: seed 40200000, 90 minutes, 9 UAVs, four grids with different weather.
Every position, time, surveyed cell and battery change comes from the log of the simulator.
Only the moving blue dot is a drawing: the real upload takes 2.2 seconds."""
import math
import sys
from bisect import bisect_right
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/images"
SEED, FLEET, SETTING = 40200000, 9, "default"
NAMES = dict(fog_3="Fog", clean="Clear", contrast_3="Low contrast", frost_3="Frost")
THEMES = dict(light=dict(bg="#ffffff", card="#f6f8fa", ink="#191919", soft="#5f5f5f", cell="#e9ecef", line="#c9ced4", blue="#257de0", blue2="#a9ccf5", orange="#f47230", orange2="#fbcdb4", ring="#ffffff"),
              dark=dict(bg="#0d1117", card="#161b22", ink="#efefef", soft="#a5a5a5", cell="#21262d", line="#3a414a", blue="#338ced", blue2="#1c4a7d", orange="#e76624", orange2="#6e3518", ring="#0d1117"))


def font(size, bold=False):
    for name in (("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def simulate():
    """Run the stored mission again and turn its log into flight legs."""
    sys.path[:0] = [str(ROOT / "experiments/09_objects_found")]
    import confirm
    M = confirm.M
    w = M.F.Map(SETTING, SEED)
    cond = M.conditions(w, SEED, "weather")
    run, link = M.simulate(w, "field_light", FLEET, .5)
    used, start = [], M.start
    M.start = lambda c, st: (used.append((c, st)), start(c, st))[1]
    result = M.score(run.log, w, cond, "hawk", 4, link, SEED)
    M.start = start
    used = used[::2]                       # one call for the chosen knowledge, one for the UAV's own
    stored = [r for r in M.F.unpack(ROOT / "results/09_objects_found/confirm_final.zst") if (r["setting"], r["seed"], r["case"], r["fleet"], r["arm"]) == (SETTING, SEED, "weather", FLEET, "HAWK new: field-only help + knowledge")]
    assert len(stored) == 1 and math.isclose(stored[0]["found"], result["found"], rel_tol=1e-9), "this run differs from the stored mission"
    path, cells, legs, open_leg, k = {u: [(0., 1000., 1000.)] for u in range(1, FLEET + 1)}, [], [], {}, 0
    for e in run.log:
        u = e["u"]
        if e["e"] == "assign":
            open_leg[u] = e
            path[u].append((e["t"] if e["kind"] == "field" else max(e["ready"], e["t"]), *path[u][-1][1:]))
        elif e["e"] == "work":
            a, t = open_leg.pop(u), w.tracks[e["g"]]
            c, st = used[k]
            k += 1
            known = st is not None and st[0] == c
            clock = lambda s: a["arrival"] + s - t.offset[e["lo"]][0]
            ops = [o for i in range(e["lo"], e["end"]) for o in (t.segments[i][t.op0[i]:] if i == e["lo"] else t.segments[i])]
            now, P = a["arrival"], [(a["arrival"], *ops[0].start)]
            for o in ops:
                now += o.seconds
                P.append((now, *o.end))
            path[u] += P
            legs.append(dict(u=u, g=e["g"], known=known, kind=a["kind"], points=P))
            for i in range(e["lo"], e["end"]):
                if t.keys[i][0] == "G":
                    cells.append((clock(t.seconds[i + 1]), w.world.tasks[t.keys[i]].cell, known))
        elif e["e"] == "land":
            path[u].append((e["t"], 1000., 1000.))
    return dict(world=w.world, cond=cond, log=run.log, path=path, cells=sorted(cells), legs=legs, total=len(w.world.cells), found=result["found"])


def where(P, t):
    i = bisect_right(P, (t, 1e9, 1e9))
    if i == 0:
        return P[0][1:]
    if i == len(P):
        return P[-1][1:]
    (a, x, y), (b, u, v) = P[i - 1], P[i]
    f = 0 if b == a else (t - a) / (b - a)
    return x + f * (u - x), y + f * (v - y)


def drone(d, x, y, s, colour, ring):
    for q in ((-1, -1), (1, 1), (-1, 1), (1, -1)):
        d.line([x, y, x + q[0] * s * .62, y + q[1] * s * .62], fill=ring, width=round(s * .52))
    for q in ((-1, -1), (1, 1), (-1, 1), (1, -1)):
        cx, cy, r = x + q[0] * s * .62, y + q[1] * s * .62, s * .42
        d.line([x, y, cx, cy], fill=colour, width=max(2, round(s * .2)))
        d.ellipse([cx - r - s * .1, cy - r - s * .1, cx + r + s * .1, cy + r + s * .1], fill=ring)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=colour, width=max(2, round(s * .17)))
    d.ellipse([x - s * .34, y - s * .34, x + s * .34, y + s * .34], fill=colour)


def base(d, x, y, s, T):
    d.ellipse([x - s, y - s, x + s, y + s], fill=T["ring"], outline=T["ink"], width=max(2, round(s * .14)))
    d.line([x, y - s * .35, x - s * .36, y + s * .52], fill=T["ink"], width=max(2, round(s * .13)))
    d.line([x, y - s * .35, x + s * .36, y + s * .52], fill=T["ink"], width=max(2, round(s * .13)))
    d.line([x - s * .2, y + s * .16, x + s * .2, y + s * .16], fill=T["ink"], width=max(2, round(s * .11)))
    d.ellipse([x - s * .17, y - s * .62, x + s * .17, y - s * .28], fill=T["ink"])


# ------------------------------------------------------------------ animation
def story(S):
    """Text for each part of the mission. Names and times are read from the log."""
    L = S["log"]
    first = next(e for e in L if e["e"] == "retire" and S["cond"][e["g"]] == "fog_3")
    heir = next(e for e in L if e["e"] == "assign" and e["kind"] == "replacement" and e["g"] == first["g"])
    help_ = next(e for e in L if e["e"] == "assign" and e["kind"] == "field" and e["g"] != next(l["g"] for l in S["legs"][::-1] if l["u"] == e["u"] and l["points"][0][0] < e["t"]))
    leg = next(l for l in S["legs"] if l["u"] == help_["u"] and l["points"][0][0] >= help_["t"])
    assert leg["known"] and leg["g"] == help_["g"]                    # it really loads knowledge of that condition
    where_ = NAMES[S["cond"][help_["g"]]].lower()
    n0 = sum(e["e"] == "assign" and e["t"] == 0 for e in L)
    end = max(e["t"] for e in L if e["e"] == "work")
    again = next(e for e in L if e["e"] == "assign" and e["kind"] == "replacement" and e["t"] > help_["t"] + 60)
    left = heir["hi"] - heir["lo"]
    return first, heir, help_, end, [
        (0, f"{n0} UAVs start.", "Each one adapts its detector to the weather of its grid."),
        (first["t"] - 25, f"UAV {first['u']} reaches its battery limit.", "Its unfinished work and its fog knowledge go to the base station."),
        (heir["arrival"] - 45, f"UAV {heir['u']} continues in the fog.", f"It starts with the knowledge of UAV {first['u']}, not from zero."),
        (heir["arrival"] + 330, "The other grids are handed over, too.", "Used batteries are changed at the base station."),
        (help_["t"] - 15, f"UAV {help_['u']} is finished and helps.", f"It flies to the {where_} grid and loads the {where_} knowledge."),
        (again["t"] - 20, "Charged UAVs return to the field.", "Each one loads the knowledge that fits its grid best."),
        (end - 1, *(("All work is finished.", f"Time: {end / 60:.1f} minutes.") if len(S["cells"]) == S["total"] else ("The mission ends.", f"{100 * len(S['cells']) / S['total']:.0f}% of the cells are surveyed.")))]


def movie(S, theme, W=1200, H=760):
    T = THEMES[theme]
    first, heir, help_, end, text = story(S)
    times, t = [], 0.
    slow = [(first["t"] - 60, heir["arrival"] + 60, 6.5), (help_["t"] - 60, help_["t"] + 210, 8.)]
    while t < end:
        times.append(t)
        t += next((s for a, b, s in slow if a <= t < b), 42.)
    times += [end + 1]
    m, x0, y0 = 700 / 2000, 30, 30
    XY = lambda p: (x0 + p[0] * m, y0 + (2000 - p[1]) * m)
    boxes = {c.id: c for c in S["world"].cells}
    big, mid, small, tiny = font(29, True), font(21), font(19), font(19, True)
    still = Image.new("RGB", (W, H), T["bg"])
    d = ImageDraw.Draw(still)
    rect = lambda c: (*XY((c.bounds[0], c.bounds[3])), *XY((c.bounds[2], c.bounds[1])))
    for c in boxes.values():
        a = rect(c)
        d.rectangle([a[0] + 1, a[1] + 1, a[2] - 1, a[3] - 1], fill=T["cell"])
    frames, done, prev = [], 0, still
    sends = [(e["t"], e["u"], where(S["path"][e["u"]], e["t"]), e) for e in S["log"] if e["e"] == "recover"]
    for t in times:
        while done < len(S["cells"]) and S["cells"][done][0] <= t:
            _, cid, known = S["cells"][done]
            a = rect(boxes[cid])
            d.rectangle([a[0] + 1, a[1] + 1, a[2] - 1, a[3] - 1], fill=T["blue2" if known else "orange2"])
            done += 1
        f = still.copy()
        q = ImageDraw.Draw(f)
        mx, my = XY((1000, 1000))
        q.line([x0, my, x0 + 700, my], fill=T["bg"], width=7)
        q.line([mx, y0, mx, y0 + 700], fill=T["bg"], width=7)
        for g in S["world"].grids:
            b, name = g.bounds, NAMES[S["cond"][g.id]]
            px, py = (x0 + 10 if b[0] == 0 else x0 + 690 - q.textlength(name, tiny)), (y0 + 662 if b[1] == 0 else y0 + 8)
            q.rounded_rectangle([px - 5, py - 1, px + q.textlength(name, tiny) + 5, py + 27], 5, fill=T["bg"])
            q.text((px, py), name, T["ink"], tiny)
        inair = 0
        for u, P in S["path"].items():
            x, y = where(P, t)
            if math.hypot(x - 1000, y - 1000) < 8:
                continue
            inair += 1
            leg = next((l for l in S["legs"] if l["u"] == u and l["points"][0][0] - 140 <= t <= l["points"][-1][0] + 1), None)
            back = leg is None
            col = T["soft"] if back else T["blue" if leg["known"] else "orange"]
            X, Y = XY((x, y))
            drone(q, X, Y, 15, col, T["ring"])
            lab = str(u)
            q.rounded_rectangle([X + 17, Y - 27, X + 23 + q.textlength(lab, tiny), Y - 3], 5, fill=T["bg"])
            q.text((X + 20, Y - 28), lab, T["ink"], tiny)
        for ts, u, p, e in sends:
            if 0 <= t - ts < 75:
                z = (t - ts) / 75
                X, Y = XY((p[0] + z * (1000 - p[0]), p[1] + z * (1000 - p[1])))
                A = XY(p)
                q.line([*A, mx, my], fill=T["blue"], width=2)
                q.ellipse([X - 9, Y - 9, X + 9, Y + 9], fill=T["blue"], outline=T["ring"], width=2)
        base(q, mx, my, 22, T)
        # right side: time, what happens, progress, colours
        X = 770
        q.text((X, 26), "Simulated mission", T["soft"], small)
        q.text((X, 50), f"{min(t, end) / 60:.0f} min", T["ink"], font(62, True))
        head, body = next((a, b) for s, a, b in reversed(text) if t >= s)
        y = 165
        for words, fo, colr, step in ((head, big, T["ink"], 38), (body, mid, T["soft"], 31)):
            row = ""
            for w_ in words.split():
                if q.textlength(row + " " + w_, fo) > W - X - 25:
                    q.text((X, y), row, colr, fo)
                    y, row = y + step, w_
                else:
                    row = (row + " " + w_).strip()
            q.text((X, y), row, colr, fo)
            y += step + 6
        n = sum(1 for c in S["cells"] if c[0] <= t)
        q.text((X, 400), f"Surveyed cells: {math.floor(100 * n / S['total'])}%", T["ink"], small)
        q.rounded_rectangle([X, 432, W - 35, 448], 8, fill=T["cell"])
        if n:
            q.rounded_rectangle([X, 432, X + max(16, (W - 35 - X) * n / S["total"]), 448], 8, fill=T["ink"])
        q.text((X, 462), f"UAVs in the air: {inair}", T["soft"], small)
        for i, (c, c2, words) in enumerate((("orange", "orange2", "starts from the original detector"), ("blue", "blue2", "starts with handed-over knowledge"))):
            yy = 540 + 42 * i
            q.rectangle([X, yy + 2, X + 24, yy + 26], fill=T[c2])
            drone(q, X + 47, yy + 14, 12, T[c], T["bg"])
            q.text((X + 72, yy), words, T["ink"], small)
        q.ellipse([X + 3, 631, X + 21, 649], fill=T["blue"])
        q.text((X + 72, 627), "knowledge and unfinished work", T["ink"], small)
        q.text((X, 702), f"Seed {SEED}, {FLEET} UAVs, 2 x 2 km", T["soft"], small)
        frames.append(f)
    ref = Image.new("RGB", (W, H * 3))
    for i, k in enumerate((0, len(frames) // 2, len(frames) - 1)):
        ref.paste(frames[k], (0, H * i))
    pal = ref.quantize(128, dither=Image.Dither.NONE)
    P, free = pal.getpalette()[:384], set(range(128))      # keep the main colours exact
    for c in dict.fromkeys(T.values()):
        rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        j = min(free, key=lambda j: sum((P[3 * j + i] - rgb[i]) ** 2 for i in range(3)))
        P[3 * j:3 * j + 3] = rgb
        free.discard(j)
    for j in free:                                         # Pillow looks colours up in steps of 4, so near neighbours must be exact too
        for c in T.values():
            rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
            if max(abs(P[3 * j + i] - rgb[i]) for i in range(3)) <= 5:
                P[3 * j:3 * j + 3] = rgb
                break
    pal.putpalette(P)
    out = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    name = OUT / f"mission-{theme}.gif"
    out[0].save(name, save_all=True, append_images=out[1:], duration=[80] * (len(out) - 1) + [3500], loop=0, optimize=False, disposal=1)
    print(name.name, "surveyed", len(S["cells"]), "of", S["total"], "found", round(S["found"], 3), len(frames), "frames", round(name.stat().st_size / 1e6, 2), "MB")


# ------------------------------------------------------------------ banner and preview picture
def flight(d, S, T, place, width, dots):
    for known in (False, True):
        for l in S["legs"]:
            if l["known"] == known:
                d.line([place(p[1:]) for p in l["points"]], fill=T["blue" if known else "orange"], width=width, joint="curve")
    for u, P in S["path"].items():
        last = [l for l in S["legs"] if l["u"] == u][-1]
        if dots:
            x, y = place(last["points"][-1][1:])
            drone(d, x, y, dots, T["blue" if last["known"] else "orange"], T["ring"])


def picture(S, theme, W, H, file, title, sub, solid, cx, sx, sy):
    k = 2
    T = THEMES[theme]
    im = Image.new("RGBA", (W * k, H * k), T["bg"] if solid else (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy, sx, sy, sh = W * k * cx, H * k * .5, H * k * sx, H * k * sy, -.36      # the square area, seen at an angle
    place = lambda p: (cx + sx * (p[0] - 1000) / 1000 - sh * sx * (p[1] - 1000) / 1000 * .9, cy - sy * (p[1] - 1000) / 1000)
    for g in S["world"].grids:
        a, b, c, e = g.bounds
        i = 14
        d.polygon([place(p) for p in ((a + i, b + i), (c - i, b + i), (c - i, e - i), (a + i, e - i))], fill=T["cell"])
    flight(d, S, T, place, round(H * k / 190), H * k / 30)
    base(d, *place((1000, 1000)), H * k / 21, T)
    x = W * k * (.05 if solid else .02)
    y = H * k * (.5 if not solid else .47)
    f1, f2 = font(round(H * k * title), True), font(round(H * k * sub))
    d.text((x - H * k * .012, y - H * k * .02), "HAWK", T["ink"], f1, anchor="ls")
    for i, row in enumerate(("Handoff of Active Workloads and", "Knowledge for Service Continuity", "in UAV Fleets")):
        d.text((x, y + H * k * (sub * 1.55 + i * sub * 1.38)), row, T["soft"], f2, anchor="ls")
    im.convert("RGB" if solid else "RGBA").save(OUT / file, optimize=True)
    print(file, im.size, round((OUT / file).stat().st_size / 1e6, 2), "MB")


def main():
    S = simulate()
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for theme in (what.split(":")[1:] or THEMES):
        if what.split(":")[0] in ("all", "banner"):
            picture(S, theme, 840, 300, f"banner-{theme}.png", .34, .062, False, .702, .59, .44)
        if what.split(":")[0] in ("all", "movie"):
            movie(S, theme)
    if what in ("all", "preview"):
        picture(S, "light", 640, 320, "social-preview.png", .215, .043, True, .69, .44, .36)


if __name__ == "__main__":
    main()
