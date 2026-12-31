import Mathlib.Data.Set.Subsingleton

namespace MCEGRules

theorem twoWitnesses {α : Type} (a b : α) (s : Set α)
    (left : a ∈ s) (right : b ∈ s) (distinct : a ≠ b) : s.Nontrivial :=
  Set.nontrivial_of_mem_mem_ne left right distinct

end MCEGRules
