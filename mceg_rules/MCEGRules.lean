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

theorem failureFromExceededUpperLimit {α β : Type} [Preorder β]
    (x : α) (f : α → β) (a t : β) (c : α → Prop)
    (value : f x = a) (above : t < a) (limit : ∀ y, c y → f y ≤ t) :
    ¬ c x := by
  intro passes
  exact (not_le_of_gt above) (value ▸ limit x passes)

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

theorem nonimplicationFromCounterexample {α : Type} (d : Set α) (x : α) (p q : α → Prop)
    (member : x ∈ d) (holds : p x) (failure : ¬ q x) :
    ¬ ∀ z ∈ d, p z → q z :=
  fun implies => failure (implies x member holds)

theorem uniqueMinimizerFromSeparatedBounds {α β : Type} [Preorder β]
    (d : Set α) (f : α → β) (x : α) (u l : β)
    (member : x ∈ d) (upper : f x ≤ u) (gap : u < l)
    (others : ∀ z ∈ d, z ≠ x → l ≤ f z) :
    x ∈ d ∧ ∀ z ∈ d, z ≠ x → f x < f z :=
  ⟨member, fun z hz ne => strictOrderFromSeparatedBounds (f x) u l (f z) upper gap (others z hz ne)⟩

theorem infeasibilityOnSubset {α β : Type} [LE β] (a b : Set α) (f : α → β) (t : β)
    (inclusion : a ⊆ b) (excluded : ¬ ∃ x ∈ b, f x ≤ t) :
    ¬ ∃ x ∈ a, f x ≤ t := by
  rintro ⟨x, hx, fits⟩
  exact excluded ⟨x, inclusion hx, fits⟩

end MCEGRules
