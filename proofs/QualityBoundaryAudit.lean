import Mathlib

namespace QualityBoundaryAudit

def d (n t : ℝ) : ℝ := (n - 1) + (n - 2) * t

theorem boundary_factor {n r t : ℝ} (free : t^2 * (1+t)^2 = r * d n t) :
    ((1+t)^3 - 2*r) * d n t = (1+t)^2 * ((n-1)+(2*n-3)*t+(n-4)*t^2) := by
  calc
    _ = (1+t)^3 * d n t - 2 * (r * d n t) := by ring
    _ = (1+t)^3 * d n t - 2 * (t^2 * (1+t)^2) := by rw [free]
    _ = _ := by unfold d; ring

theorem four_sites_exclude_negative_initial_slope {n r t : ℝ}
    (hn : 4 ≤ n) (ht : 0 < t) (free : t^2 * (1+t)^2 = r * d n t) :
    0 < (1+t)^3 - 2*r := by
  have hn1 : 0 < n-1 := by linarith
  have hd : 0 < d n t := by
    unfold d
    exact add_pos_of_pos_of_nonneg hn1 (mul_nonneg (by linarith) ht.le)
  have hc : 0 < (n-1)+(2*n-3)*t+(n-4)*t^2 := by
    apply add_pos_of_pos_of_nonneg
    · exact add_pos_of_pos_of_nonneg hn1 (mul_nonneg (by linarith) ht.le)
    · exact mul_nonneg (by linarith) (sq_nonneg t)
  have hprod : 0 < ((1+t)^3 - 2*r) * d n t := by
    rw [boundary_factor free]
    exact mul_pos (sq_pos_of_pos (by linarith)) hc
  exact pos_of_mul_pos_left hprod hd.le

noncomputable def price (n r Q : ℝ) : ℝ :=
    (Q - r * d n Q / (Q * (1+Q)^2)) / n

noncomputable def threshold (n r Q : ℝ) : ℝ :=
    (2*Q*(1+Q)^2 + r*((n-2) + 2/(1+Q))) / n

noncomputable def siteProfit (n r Q : ℝ) : ℝ :=
    Q^2/(2*n^2) + r*(1+2*Q)/(n^2*(1+Q)^2)

theorem profit_difference_factor {n r t q : ℝ}
    (hn : 0 < n) (ht : 0 < t) (hq : t < q) :
    2*n^2*(1+q)^2*(1+t)^2*(siteProfit n r q - siteProfit n r t) =
      (q-t)*((q+t)*(1+q)^2*(1+t)^2 - 2*r*(q+t+2*q*t)) := by
  have hn0 : n ≠ 0 := ne_of_gt hn
  have ht0 : 1+t ≠ 0 := ne_of_gt (by linarith)
  have hq0 : 1+q ≠ 0 := ne_of_gt (by linarith)
  unfold siteProfit
  field_simp [hn0, ht0, hq0]
  ring

theorem four_sites_gain_at_higher_equilibrium_output {n r t q : ℝ}
    (hn : 4 ≤ n) (ht : 0 < t) (hq : t < q)
    (free : t^2 * (1+t)^2 = r * d n t) :
    siteProfit n r t < siteProfit n r q := by
  have hnp : 0 < n := by linarith
  have hqp : 0 < q := ht.trans hq
  have hsum : 0 < q+t+2*q*t := by nlinarith
  have hbase : 0 < ((1+t)^3-2*r)*(q+t+2*q*t) :=
    mul_pos (four_sites_exclude_negative_initial_slope hn ht free) hsum
  have hremaining : 0 < (q-t)*(q^2+2*q*t+2*q+t)*(1+t)^2 := by
    exact mul_pos (mul_pos (sub_pos.mpr hq) (by nlinarith))
      (sq_pos_of_pos (by linarith))
  have hbracket : 0 < (q+t)*(1+q)^2*(1+t)^2 - 2*r*(q+t+2*q*t) := by
    calc
      0 < ((1+t)^3-2*r)*(q+t+2*q*t) + (q-t)*(q^2+2*q*t+2*q+t)*(1+t)^2 :=
        add_pos hbase hremaining
      _ = _ := by ring
  have hproduct : 0 < 2*n^2*(1+q)^2*(1+t)^2*(siteProfit n r q-siteProfit n r t) := by
    rw [profit_difference_factor hnp ht hq]
    exact mul_pos (sub_pos.mpr hq) hbracket
  have hfactor : 0 ≤ 2*n^2*(1+q)^2*(1+t)^2 := by positivity
  exact sub_pos.mp (pos_of_mul_pos_right hproduct hfactor)

noncomputable def platformProfit (n r v Q : ℝ) : ℝ :=
    v*Q/(1+Q) - price n r Q * Q

theorem exact_witness :
    price 2 36 2 = 0 ∧ threshold 2 36 2 = 30 ∧
    price 2 36 3 = 9/8 ∧ threshold 2 36 3 = 57 ∧
    siteProfit 2 36 2 = 11/2 ∧ siteProfit 2 36 3 = 81/16 ∧
    siteProfit 2 36 3 < siteProfit 2 36 2 ∧
    platformProfit 2 36 57 3 - platformProfit 2 36 57 2 = 11/8 := by
  norm_num [d, price, threshold, siteProfit, platformProfit]

#print axioms boundary_factor
#print axioms four_sites_exclude_negative_initial_slope
#print axioms profit_difference_factor
#print axioms four_sites_gain_at_higher_equilibrium_output
#print axioms exact_witness

end QualityBoundaryAudit
