import MCEGRules

open MCEGRules

variable {α β : Type} [Preorder β]

theorem excludeSubset (small large : Set α) (f : α → β) (l t : β)
    (bound : ∀ x ∈ large, l ≤ f x) (above : t < l) (included : small ⊆ large) :
    ¬ ∃ x ∈ small, f x ≤ t :=
  infeasibilityOnSubset small large f t included
    (infeasibleFromLowerBound large f l t bound above)

theorem compareMinimum (d : Set α) (f : α → β) (x : α) (a u l b : β)
    (member : x ∈ d) (score : f x ≤ a) (upper : a ≤ u) (gap : u < l) (lower : l ≤ b)
    (others : ∀ z ∈ d, z ≠ x → b ≤ f z) :
    x ∈ d ∧ ∀ z ∈ d, z ≠ x → f x < f z :=
  uniqueMinimizerFromSeparatedBounds d f x a b member score
    (strictOrderFromSeparatedBounds a u l b upper gap lower) others

theorem rejectByLimit (x : α) (f : α → β) (t u l a : β) (c e : α → Prop)
    (value : f x = a) (upper : t ≤ u) (gap : u < l) (lower : l ≤ a)
    (limit : ∀ y, c y → f y ≤ t) (required : ∀ y, e y → c y) :
    ¬ e x :=
  ineligibleFromFailedCondition x e c required
    (failureFromExceededUpperLimit x f a t c value
      (strictOrderFromSeparatedBounds t u l a upper gap lower) limit)

#print axioms excludeSubset
#print axioms compareMinimum
#print axioms rejectByLimit
