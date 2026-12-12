"""Two consecutive hits with radial evasion, pursuer speed <= 12, evader speed 4.

Pass three simultaneous distances in world units as integers or Fractions.
This evaluates the bound for those distances, without enclosing sensor error.
It does not solve the routing problem. Do not sum this bound over overlapping pairs.
"""
from fractions import Fraction as Q

def pair_floor(first, second, gap):
    """Exact rational lower bound in seconds until the second hit, in this order."""
    d, e, s = map(Q, (first, second, gap))
    if not (d >= 0 and e >= 0 and 0 < s <= d+e and abs(e-d) <= s):
        raise ValueError("invalid triangle or nonpositive gap")
    # Use the eight-piece envelope from q=1 toward q=-1.
    q = (e-d)/s
    g = upper = Q(1)
    for low, slope in [(98,Q(1,3)), (95,Q(38,100)), (90,Q(42,100)), (83,Q(45,100)),
                       (71,Q(474,1000)), (-70,Q(49,100)), (-85,Q(45,100)), (-100,Q(37,100))]:
        lower = Q(low,100)
        if q >= lower:
            return (d+s*(g+(upper-q)*slope))/8
        g += (upper-lower)*slope
        upper = lower
    raise AssertionError("unreachable")

if __name__ == "__main__":
    assert pair_floor(8,16,8)==2
    assert pair_floor(10,10,10)==(10+10*Q(110651,75000))/8
    assert pair_floor(0,8,8)==1
    print("two-target examples passed")
