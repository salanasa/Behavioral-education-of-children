#!/usr/bin/env python3
"""Fail if internal working notes leak into the manuscript."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BAD = [
    r"[✅🔶❌]", r"قيد التحقق", r"قيد المطابقة", r"يُراجَع", r"تُراجَع", r"تُراجع", r"يُراجع",
    r"تُطابَق", r"لم تُطابَق", r"رُفض", r"حالة التحقق", r"سجل التحقيق", r"ملاحظة تحريرية",
    r"legal-framework", r"sources/", r"research/", r"verification-log", r"قبل الطباعة",
    r"نقلاً عن بحث", r"cdc\.gov", r"\bTODO\b",
    r"لم يتسن", r"يراجع الأصل", r"ينبغي التحقق", r"رفض الوصول", r"تعذر الوصول", r"تقرير الوكيل",
    r"\.md\b", r"INTERNAL_", r"الوكيل",
    # editorial directive 10/12/2026: no hadith gradings or evidence ranks in the book
    r"(السند|الإسناد|إسناده|سندها|سنده)\s*(صحيح|حسن|ضعيف|موثق|مجهول|مرسل)", r"«(صحيح|حسن|موثق|ضعيف|مرسل|مجهول)»",
    r"الحديث الصحيح", r"رواية (صحيحة|حسنة|ضعيفة|موثقة|مرسلة)", r"موثق(ة)? السند", r"ضعيف(ة)? (السند|على المشهور)",
    r"مرسل(ة)?\b", r"مجهول(ة)? السند", r"استئناس|نستأنس|للاستدلال|تأييداً لا دليلاً|بلا سند|بلا إسناد",
    r"عند المجلسي", r"وصفه المناوي", r"مرتبة الاستشهاد",
]
bad = re.compile("|".join(BAD))
errors = 0
for f in sorted((ROOT / "manuscript").glob("*.md")):
    for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        m = bad.search(line)
        if m:
            errors += 1
            print(f"{f.name}:{i}: «{m.group(0)}» -> {line[:90]}")
print("OK" if not errors else f"{errors} problem(s)")
sys.exit(1 if errors else 0)
