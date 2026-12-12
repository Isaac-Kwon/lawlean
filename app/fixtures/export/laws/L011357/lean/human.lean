-- 개인정보 보호법 (법령ID 011357, MST 289415), legalize-kr 430ea6e8
namespace Example.L011357
opaque Entity : Type
opaque Controller : Entity → Prop
opaque DataSubject : Entity → Prop
opaque Consented : Entity → Entity → Prop
opaque Collects : Entity → Prop
opaque Notifies : Entity → Entity → Prop
def May (p : Prop) : Prop := p
def Must (p : Prop) : Prop := p
/-- 제15조제1항: 개인정보처리자는 … 개인정보를 수집할 수 있으며 -/
def A15_P1_N1 (x y : Entity) : Prop :=
  Controller x ∧ DataSubject y ∧ Consented y x → May (Collects x)
/-- 제15조제2항: 동의를 받을 때에는 … 알려야 한다 -/
def A15_P2_N2 (x y : Entity) : Prop :=
  Controller x ∧ Consented y x → Must (Notifies x y)
/-- 제22조제1항: 명확하게 인지할 수 있도록 알리고 동의를 받아야 한다 -/
def A22_P1_N1 (x y : Entity) : Prop :=
  Controller x ∧ Consented y x → Must (Notifies x y)
end Example.L011357
