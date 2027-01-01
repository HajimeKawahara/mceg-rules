import Mathlib.Data.Set.Subsingleton

namespace MCEGRules

theorem twoWitnesses {α : Type} (a b : α) (s : Set α)
    (left : a ∈ s) (right : b ∈ s) (distinct : a ≠ b) : s.Nontrivial :=
  Set.nontrivial_of_mem_mem_ne left right distinct

theorem infeasibleFromLowerBound {α β : Type} [Preorder β]
    (d : Set α) (f : α → β) (l t : β)
    (bound : ∀ x ∈ d, l ≤ f x) (gap : t < l) :
    ¬ ∃ x ∈ d, f x ≤ t := by
  rintro ⟨x, hx, fits⟩
  exact (not_le_of_gt gap) (le_trans (bound x hx) fits)

theorem ineligibleFromFailedCondition {α : Type} (x : α) (e c : α → Prop)
    (necessary : ∀ y, e y → c y) (failure : ¬ c x) : ¬ e x :=
  fun eligible => failure (necessary x eligible)

theorem nonoptimalFromBetterFeasible {α β : Type} [Preorder β]
    (d : Set α) (f : α → β) (x y : α)
    (candidate : x ∈ d) (witness : y ∈ d) (better : f y < f x) :
    x ∈ d ∧ ¬ ∀ z ∈ d, f x ≤ f z :=
  ⟨candidate, fun best => (not_le_of_gt better) (best y witness)⟩

theorem strictOrderFromSeparatedBounds {β : Type} [Preorder β] (a u l b : β)
    (upper : a ≤ u) (gap : u < l) (lower : l ≤ b) : a < b :=
  lt_of_le_of_lt upper (lt_of_lt_of_le gap lower)

theorem nonoptimalFromScoreValues {α β : Type} [Preorder β]
    (d : Set α) (f : α → β) (x y : α) (a b : β)
    (candidate : x ∈ d) (witness : y ∈ d)
    (left : f y = a) (right : f x = b) (better : a < b) :
    x ∈ d ∧ ¬ ∀ z ∈ d, f x ≤ f z :=
  nonoptimalFromBetterFeasible d f x y candidate witness (by rw [left, right]; exact better)

end MCEGRules
