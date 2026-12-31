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

end MCEGRules
