"""Independent exact checks. This file is never passed to the model roles."""
from sympy import Rational, diff, factor, simplify, sqrt, symbols

n, r, v, x, s, q, t = symbols('N r v x S Q t', positive=True)
d = lambda z: (n - 1) + (n - 2) * z
price = lambda z: (z - r * d(z) / (z * (1 + z)**2)) / n
profit = lambda z: z**2 / (2 * n**2) + r * (1 + 2*z) / (n**2 * (1 + z)**2)
value = lambda z: (2*z*(1 + z)**2 + r*((n - 2) + 2/(1 + z))) / n
free_r = t**2 * (1 + t)**2 / d(t)
click = x / ((x + s) * (1 + x + s))

identities = {
    'individual click derivative': diff(click, x) - (s*(1 + s) - x**2) / ((x + s)**2 * (1 + x + s)**2),
    'platform marginal threshold': (1 + q)**2 * diff(q * price(q), q) - value(q),
    'website equilibrium profit': r/(n * (1 + q)) + price(q)*q/n - q**2/(2*n**2) - profit(q),
    'website derivative': diff(profit(q), q) - q/n**2 * (1 - 2*r/(1 + q)**3),
    'website profit difference': 2*n**2*(1 + q)**2*(1 + t)**2*(profit(q) - profit(t)) - (q - t)*((q + t)*(1 + q)**2*(1 + t)**2 - 2*r*(q + t + 2*q*t)),
    'website-count boundary': (((1 + t)**3 - 2*r)*d(t) - (1 + t)**2*((n - 1) + (2*n - 3)*t + (n - 4)*t**2)).subs(r, free_r),
}
for label, expression in identities.items():
    assert factor(expression) == 0, label
    print('PASS:', label)

assert factor(((1 + t)**3 - 2*free_r).subs(n, 2) - (1 - t)*(1 + 2*t)*(1 + t)**2) == 0
t3 = (3 + sqrt(17))/2
r3 = simplify(free_r.subs({n:3, t:t3}))
assert simplify(r3 - (5 + sqrt(17))**3/16) == 0
print('N=2 click threshold: 4')
print('N=3 click threshold:', r3, '≈', r3.evalf(8))

example = {n:2, r:36}
two, three = Rational(2), Rational(3)
assert price(two).subs(example) == 0 and value(two).subs(example) == 30
assert price(three).subs(example) == Rational(9, 8) and value(three).subs(example) == 57
assert profit(two).subs(example) == Rational(11,2) and profit(three).subs(example) == Rational(81,16)
platform = lambda z: (v*z/(1 + z) - price(z)*z).subs({**example, v:57})
assert platform(three) - platform(two) == Rational(11,8)
print('Exact witness: N=2, r=36, v=57; Q: 2→3; p*=9/8; per-site profit: 11/2→81/16; platform gain: 11/8')
