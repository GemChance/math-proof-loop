import Mathlib.NumberTheory.Real.Irrational

namespace MathProofLoop

-- Independently check the exact mathematical statement against Mathlib.
theorem sqrt_two_irrational : Irrational (Real.sqrt 2) := irrational_sqrt_two

#print axioms sqrt_two_irrational

end MathProofLoop
