"""Independent equations. No dependency on the simulation or its policy."""
from math import hypot, fsum

def reference(*, energy, capacity, safety, point, endpoint, base, travel_w, speed,
              size, rate, serialization_s, hover_w, radio_w, delay, next_s,
              power, fixed=None, current_due=True, next_due=True, eps=1e-8):
    if min(capacity, speed, rate) <= 0 or min(size, serialization_s, delay, next_s) < 0:
        raise ValueError('Invalid state')
    coefficient = travel_w / speed
    def recovery(x):
        return hypot(x[0]-base[0], x[1]-base[1])*coefficient
    wire = size / (rate/8)
    serialize = serialization_s * hover_w
    tx = wire * radio_w
    preserve = fsum((serialize, tx, delay*radio_w))
    r0, r1 = recovery(point), recovery(endpoint)
    now = fsum((r0, safety, preserve if current_due else 0.))
    after = fsum((r1, safety, preserve if next_due else 0.))
    fixed_stop = fixed is not None and energy <= capacity*fixed+eps
    stop = fixed_stop or energy <= now+eps or energy-next_s*power < after-eps
    return dict(wire_s=wire, serialize_j=serialize, tx_j=tx, preservation_j=preserve,
                return_j=r0, reserve_j=safety, now_j=now, next_j=after,
                percentage=now/capacity*100., stop=bool(stop))
