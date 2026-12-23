# -*- coding: utf-8 -*-
"""修正 cq_user 外键列类型（Integer 与主键保持一致）。"""
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "app" / "models" / "__init__.py"
text = p.read_text(encoding="utf-8")

pairs = [
    ('user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cq_user.id", ondelete="CASCADE"), index=True)',
     'user_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_user.id", ondelete="CASCADE"), index=True)'),
    ('head_teacher_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cq_user.id"))',
     'head_teacher_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("cq_user.id"))'),
    ('teacher_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cq_user.id", ondelete="CASCADE"), index=True)',
     'teacher_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_user.id", ondelete="CASCADE"), index=True)'),
    ('teacher_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cq_user.id"), nullable=False, index=True)',
     'teacher_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_user.id"), nullable=False, index=True)'),
    ('revoked_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cq_user.id"))',
     'revoked_by: Mapped[int | None] = mapped_column(Integer, ForeignKey("cq_user.id"))'),
]
for old, new in pairs:
    if old not in text:
        raise SystemExit("NOT FOUND: " + old[:60])
    text = text.replace(old, new)
p.write_text(text, encoding="utf-8")
print("patched", len(pairs), "occurrences")
