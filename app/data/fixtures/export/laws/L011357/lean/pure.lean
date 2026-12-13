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
def A15_P1_N1 (x y : Entity) : Prop :=
  Controller x ∧ DataSubject y ∧ Consented y x → May (Collects x)
def A15_P2_N2 (x y : Entity) : Prop :=
  Controller x ∧ Consented y x → Must (Notifies x y)
def A22_P1_N1 (x y : Entity) : Prop :=
  Controller x ∧ Consented y x → Must (Notifies x y)
end Example.L011357
