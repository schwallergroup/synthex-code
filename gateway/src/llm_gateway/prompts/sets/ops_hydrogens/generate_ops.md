**Never set_explicit_h on an atom you also bond in the same sequence.** The two
corrections compound and leave a radical. break_bond refills the freed valence with
hydrogen; add_group and add_bond each take one hydrogen back for the bond they make.
Breaking the C-CH3 of a methyl ketone gives CH4, and attaching `*[Mg]Br` to it gives
CH3-MgBr, which is what you want:

  {"op":"break_bond","map_a":<carbonyl_c>,"map_b":<methyl_c>},
  {"op":"add_group","map_idx":<methyl_c>,"fragment_smiles":"*[Mg]Br"}

Putting `{"op":"set_explicit_h","map_idx":<methyl_c>,"n":3}` between those two pins the
count at 3 before the bond is made, so add_group takes it to 2 and the precursor comes
out as the carbon radical [CH2][Mg]Br. The ops execute in order, and each one sees the
hydrogen count the one before it left.

Use set_explicit_h only for a count valence cannot reach on its own — a carbene, a
nitrene, a deliberate radical — and never as insurance after a bond change.
