"""Reusable checks for a planar pursuit problem. Python 3.10+, standard library.
Positions are complex numbers. An evader moves away from the pursuer at one
third of the maximum pursuer speed. Heading is measured counterclockwise
from +x. No collision radius is added. The helpers never choose a route.

Call straight() only for constant heading at full speed. It returns the
relative position of a survivor or the exact collinear crossing length.
Roundoff-sensitive near-collinearity should be independently integrated.
numeric_floor() is a numerical diagnostic, not an interval certificate.
"""
from math import cos, sin, sqrt, acos, exp, isfinite, isclose
from typing import NamedTuple

class Segment(NamedTuple):
    relative: complex | None
    hit_length: float | None

def straight(relative: complex, heading: float, length: float) -> Segment:
    if length < 0 or not all(map(isfinite, (relative.real, relative.imag, heading, length))):
        raise ValueError('expected a finite vector, heading, and nonnegative length')
    e=complex(cos(heading),sin(heading))
    z=relative*e.conjugate()
    x,y=z.real,z.imag
    if y==0:
        if 0 <= x <= 2*length/3:
            return Segment(None,1.5*x)
        return Segment(e*(x-length*(2 if x>0 else 4)/3),None)
    r=abs(z)
    A=r+x if x>=0 else y*y/(r-x)
    B=r-x if x<=0 else y*y/(r+x)
    K=B-2*A+8*length/3
    # Find w>=1 such that B*w^2-2*A/w=K. The left side increases.
    if B==0 or A==0:
        raise ArithmeticError('near-collinear underflow, increase precision')
    lo=hi=1.
    while B*hi*hi-2*A/hi < K:
        hi*=2
        if not isfinite(hi):raise ArithmeticError('increase precision')
    for _ in range(65):
        w=(lo+hi)*.5
        if B*w*w-2*A/w < K:lo=w
        else:hi=w
    w=(lo+hi)*.5
    return Segment(e*complex(-(K+A/w)/2,y*sqrt(w)),None)

def directed_cost(a: complex,b: complex,steps: int=256) -> float:
    """a, b are relative positions. Cost is in distance units, a visited first."""
    if steps<2 or steps%2:raise ValueError('use a positive even grid')
    s=abs(a-b)
    if s==0:raise ValueError('distinct target positions required')
    alpha=acos(max(-1.,min(1.,(abs(b)-abs(a))/s)))
    def integrand(t):
        v=sin(t)
        return v*v/(3-v*cos(t))
    h=alpha/steps
    total=integrand(alpha)+sum((2 if i%2==0 else 4)*integrand(i*h) for i in range(1,steps))
    return s*exp(total*h/3)

def numeric_floor(ordered_relative_positions, speed=12.):
    """Estimated lower bound on remaining seconds for one specified visit order."""
    if speed<=0:raise ValueError('speed must be positive')
    z=tuple(ordered_relative_positions)
    if not z:return 0.
    return (abs(z[0])+sum(directed_cost(x,y) for x,y in zip(z,z[1:])))*1.5/speed

def self_test():
    assert straight(3+0j,0.,5.).hit_length==4.5
    assert straight(-3+0j,0.,3.).relative==-7+0j
    for z in [1+1j,1-2j,-5+2j,2+1e-7j,2j]:
        a=straight(z,.2,1.2).relative
        b=straight(a,.2,2.5).relative
        assert abs(b-straight(z,.2,3.7).relative)<2e-12
    assert isclose(numeric_floor([1,2],3),1.)
    assert directed_cost(1,1j)>sqrt(2.)
    print('kinematics checks passed')
if __name__=='__main__':self_test()
