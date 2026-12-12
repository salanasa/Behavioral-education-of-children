#!/usr/bin/env python3
"""يولّد manuscript/06-bibliography.md («المصادر والمراجع») من تعريفات الحواشي في المتن.

- الدراسات والمؤسسات: تُستخرج بياناتها من الحواشي نفسها (APA)، وتُزال التعليقات اللاحقة.
- التراث: قائمة يدوية بطبعات تحققنا منها (sources/verification-log.md و sources/research/*).
- لا رابط للمطبوع؛ DOI أو رابط الناشر للدراسات والوثائق.
"""
import re, glob, sys, collections

FILES = sorted(glob.glob('manuscript/0[0-5]*.md'))
txt = '\n'.join(open(f, encoding='utf8').read() for f in FILES)
defs = [m.group(2) for m in re.finditer(r'(?m)^\[\^([^\]]+)\]:\s*(.+)$', txt)]
defs = [re.sub(r'\[([^\]]*)\]\((https?://[^)]*)\)', r'\1', d) for d in defs]  # روابط المكتبة الرقمية لا تدخل القائمة

# ---------- التراث (يدوي، من بيانات مُحقَّقة) ----------
IMAMI = [
    ('ابن شهرآشوب', 'مناقب آل أبي طالب', 'تحقيق لجنة من أساتذة النجف، المطبعة الحيدرية، النجف، 1376هـ'),
    ('ابن طاووس', 'مهج الدعوات ومنهج العبادات', ''),
    ('ابن فهد الحلي', 'عدة الداعي ونجاح الساعي', 'تصحيح أحمد الموحدي القمي، مكتبة وجداني، قم'),
    ('الحر العاملي', 'وسائل الشيعة', 'تحقيق مؤسسة آل البيت (عليهم السلام) لإحياء التراث، قم، ط2، 1414هـ'),
    ('الصدوق', 'الأمالي', 'تحقيق قسم الدراسات الإسلامية، مؤسسة البعثة، قم، ط1، 1417هـ'),
    ('الصدوق', 'الخصال', ''),
    ('الصدوق', 'عيون أخبار الرضا (عليه السلام)', 'تصحيح حسين الأعلمي، مؤسسة الأعلمي، بيروت'),
    ('الصدوق', 'معاني الأخبار', 'جماعة المدرسين، قم'),
    ('الصدوق', 'من لا يحضره الفقيه', 'تصحيح علي أكبر الغفاري، جماعة المدرسين، قم، ط2، 1404هـ'),
    ('الطباطبائي، محمد حسين', 'مختصر الميزان في تفسير القرآن', 'تلخيص إلياس الكلانتري، دار أسوه، طهران، ط1، 1421هـ'),
    ('الطبرسي، الحسن بن الفضل', 'مكارم الأخلاق', 'منشورات الشريف الرضي، ط6، 1392هـ'),
    ('الطبرسي، الفضل بن الحسن', 'مجمع البيان في تفسير القرآن', 'مؤسسة الأعلمي، بيروت، ط1، 1415هـ'),
    ('الطوسي', 'الأمالي', 'تحقيق قسم الدراسات الإسلامية، مؤسسة البعثة، دار الثقافة، قم، ط1، 1414هـ'),
    ('الطوسي', 'التبيان في تفسير القرآن', 'تحقيق أحمد حبيب قصير العاملي، مكتب الإعلام الإسلامي، ط1، 1409هـ'),
    ('الكليني', 'الكافي', 'تصحيح علي أكبر الغفاري، دار الكتب الإسلامية، طهران، ط3، 1367ش (وط4، 1365ش للأجزاء المذكورة في الهوامش)'),
    ('المجلسي', 'مرآة العقول في شرح أخبار آل الرسول', 'تحقيق هاشم الرسولي، دار الكتب الإسلامية، طهران، ط2، 1404هـ'),
]
OTHER = [
    ('ابن حنبل، أحمد', 'المسند', 'دار صادر، بيروت'),
    ('الحاكم النيسابوري', 'المستدرك على الصحيحين', ''),
    ('الراغب الأصفهاني', 'المفردات في غريب القرآن', 'دفتر نشر الكتاب، ط2، 1404هـ'),
    ('الطبراني', 'المعجم الأوسط', ''),
    ('الفيومي', 'المصباح المنير', 'دار الفكر'),
    ('البخاري', 'الصحيح', 'دار الفكر، 1401هـ'),
]
# الأعمال التي يجب أن يوجد لها استعمال فعلي في الحواشي لتدخل القائمة
USED_MARKS = {
    'مناقب آل أبي طالب': 'مناقب', 'مهج الدعوات ومنهج العبادات': 'مهج الدعوات',
    'عدة الداعي ونجاح الساعي': 'عدة الداعي', 'وسائل الشيعة': 'وسائل الشيعة',
    'الأمالي': 'الأمالي', 'الخصال': 'الخصال', 'عيون أخبار الرضا (عليه السلام)': 'عيون أخبار',
    'معاني الأخبار': 'معاني الأخبار', 'من لا يحضره الفقيه': 'الفقيه',
    'مختصر الميزان في تفسير القرآن': 'الميزان', 'مكارم الأخلاق': 'مكارم الأخلاق',
    'مجمع البيان في تفسير القرآن': 'مجمع البيان', 'التبيان في تفسير القرآن': 'التبيان',
    'الكافي': 'الكافي', 'مرآة العقول في شرح أخبار آل الرسول': 'مرآة العقول',
    'المسند': 'المسند', 'المستدرك على الصحيحين': 'المستدرك', 'المفردات في غريب القرآن': 'المفردات',
    'المعجم الأوسط': 'المعجم الأوسط', 'المصباح المنير': 'المصباح المنير', 'الصحيح': 'الصحيح',
}

def fmt_classic(a, t, d):
    return f'{a}، *{t}*' + (f'، {d}.' if d else '.')

# ---------- المؤسسات ----------
INST_PREFIX = ('World Health Organization', 'UN Committee', 'United Nations', 'UNICEF',
               'American Academy of Pediatrics', 'American Psychological Association',
               'Centers for Disease', 'Council on Communications')

def cut_ref(s):
    """يقتطع المرجع نفسه ويحذف تعليق الكاتب اللاحق."""
    m = re.search(r'https?://\S+', s)
    if m:
        url = m.group(0).rstrip('.،؛);,;')
        head = s[:m.start()].rstrip()
        return head, url
    # بلا رابط: بعد آخر عنوان مائل نقتطع عند أول نقطة تلي أرقام
    m2 = re.search(r'\*[^*]+\*[^.]*?\d[^.]*\.', s)
    if m2:
        return s[:m2.end()].rstrip(), None
    m3 = re.search(r'^.*?\*[^*]+\*[^.]*\.', s)
    if m3:
        return m3.group(0).rstrip(), None
    return s.strip(), None

def clean_head(h):
    h = re.sub(r'\s*[\(\[][^)\]]*[\)\]]\s*$', '', h) if re.search(r'\((?:إرشادات|معجم|تقدير|مراجعة)', h) else h
    h = h.strip()
    if not h.endswith(('.', '؟', '!')):
        h += '.'
    return h

LAT = re.compile(r"^(?:[^\W\d_]+: )?([A-Z][\w'’\-áéíóúüöçñ ]+, [A-ZÀ-ſ].*?\(\d{4}[a-z]?(?:, [A-Za-z]+ \d+)?\)\.\s.+)$", re.S)
ARB = re.compile(r'^([؀-ۿ][؀-ۿ ،\.]{4,110}?)\s*\((\d{4})\)\.\s(.+)$', re.S)
INST_SPECIAL = re.compile(r'^(World Health Organization|UN Committee on the Rights of the Child)')

latin, arabic, inst = {}, {}, {}

def key_of(s):
    m = re.match(r"^([\w'’\-áéíóúüöçñ ]+?),", s)
    y = re.search(r'\((\d{4})', s)
    title = re.search(r'\)\.\s*(.{0,28})', s)
    return ((m.group(1) if m else s[:15]).lower(), y.group(1) if y else '', re.sub(r'\W', '', (title.group(1) if title else '').lower()))

def add(store, s):
    head, url = cut_ref(s)
    head = clean_head(head)
    k = key_of(head)
    ent = head + (f' {url}' if url else '')
    old = store.get(k)
    if old is None or len(ent) > len(old):
        # فضّل الصيغة التي فيها أسماء المؤلفين كاملة (بلا et al.) ثم الأطول
        if old is not None and 'et al.' not in old and 'et al.' in ent:
            return
        store[k] = ent

for d in defs:
    parts = re.split(r'؛\s+(?=[؀-ۿ][^()]{4,100}\(\d{4}\)\.)', d)
    for p in parts:
        p = p.strip()
        if INST_SPECIAL.match(p) or p.startswith(INST_PREFIX):
            if p.startswith('World Health Organization') and re.match(r'World Health Organization \(\d{4}\)\s*[،,]', p):
                continue  # إحالة «المرجع السابق»
            if 'المرجع السابق' in p[:120] or p.startswith('UN Committee on the Rights of the Child (2007). General comment No. 8, CRC'):
                continue
            add(inst, p)
            continue
        m = LAT.match(p)
        if m:
            add(latin, m.group(1))
            continue
        m = ARB.match(p)
        if m:
            add(arabic, p)

# إزالة التكرار بحسب العنوان، ونقل ما عنوانه عربي إلى قسم الدراسات العربية
def title_key(e):
    m = re.search(r'\)\.\s*(.+)', e)
    t = m.group(1) if m else e
    return re.sub(r'[^a-z\u0621-\u064a]', '', t.lower())[:45]
def dedupe(d):
    best = {}
    for e in d.values():
        k = title_key(e)
        if k not in best or (('et al.' in best[k] and 'et al.' not in e) or (('et al.' in best[k]) == ('et al.' in e) and len(e) > len(best[k]) and '(' in e[:90])):
            best[k] = e
    return best
latin = dedupe(latin); inst = dedupe(inst)
mixed = {k: v for k, v in latin.items() if re.search(r'[\u0600-\u06FF]', v.split('*')[0]) or re.search(r'[\u0600-\u06FF]', v)}
for k in mixed: latin.pop(k)

latin = {k: v for k, v in latin.items() if 'Al-Baldawi, Akram, & Abdulmajeed' not in v}
inst = {k: v for k, v in inst.items() if '*Violence against children* (fact sheet' not in v}
import json, os, urllib.request
CACHE = 'sources/research/crossref-authors-cache.json'
cache = json.load(open(CACHE, encoding='utf8')) if os.path.exists(CACHE) else {}
def full_authors(doi):
    if doi in cache: return cache[doi]
    try:
        req = urllib.request.Request('https://api.crossref.org/works/' + doi, headers={'User-Agent': 'book-bibliography/1.0'})
        au = json.load(urllib.request.urlopen(req, timeout=25))['message'].get('author', [])
        names = []
        for a in au:
            fam = a.get('family') or a.get('name') or ''
            giv = ' '.join(x[0] + '.' for x in re.split(r'[\s\-]+', a.get('given', '').strip()) if x and x[0].isalpha()) if a.get('given') else ''
            names.append(f'{fam}, {giv}'.rstrip(', ') if giv else fam)
        res = None
        if names:
            res = ', '.join(names[:-1]) + (', & ' if len(names) > 2 else ' & ') + names[-1] if len(names) > 1 else names[0]
        cache[doi] = res
        return res
    except Exception:
        return None
def fix_et_al(e):
    if 'et al.' not in e[:300]: return e
    m = re.search(r'https://doi\.org/(\S+)', e)
    y = re.search(r'\((\d{4}[a-z]?)\)', e)
    if not (m and y): return e
    names = full_authors(m.group(1))
    if not names: return e
    return names + ' ' + e[y.start():]
latin = {k: fix_et_al(v) for k, v in latin.items()}
os.makedirs('sources/research', exist_ok=True)
json.dump(cache, open(CACHE, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
# الاستفتاء (وثيقة مؤسسية عربية)
SISTANI = 'مكتب سماحة السيد علي السيستاني، *الاستفتاءات*، قسم «الضرب»، الاستفتاء رقم 22156. https://www.sistani.org/arabic/qa/22156/'

# ---------- ترتيب ----------
def sort_lat(items):
    return sorted(items, key=lambda x: re.sub(r'[^a-z]', '', x.lower()))
def sort_ar(items):
    return sorted(items, key=lambda x: re.sub(r'[^ء-ي]', '', x))

def used(mark):
    return mark in txt

out = ['# المصادر والمراجع', '']
out += ['## أولاً: التراث الإمامي', '']
imam = [fmt_classic(a, t, d) for a, t, d in sorted(IMAMI, key=lambda x: re.sub(r'[^ء-ي]', '', x[0] + x[1])) if used(USED_MARKS[t])]
out += [f'- {e}\n' for e in imam]
out += ['## ثانياً: تراث المذاهب الأخرى', '']
oth = [fmt_classic(a, t, d) for a, t, d in sorted(OTHER, key=lambda x: re.sub(r'[^ء-ي]', '', x[0] + x[1])) if used(USED_MARKS[t])]
out += [f'- {e}\n' for e in oth]
out += ['## ثالثاً: الكتب والمراجع العربية المعاصرة', '']
out += ['- محسني، عيسى. *أساليب تعديل سلوك الأبناء: رؤية إسلامية*. الطبعة الأولى. قسم الشؤون الفكرية والثقافية في العتبة العباسية المقدسة، 1445 هـ / 2023 م. 232 ص.\n']
out += ['## رابعاً: الدراسات والبحوث العربية', '']
out += [f'- {e}\n' for e in sort_ar(list(arabic.values()))]
out += [f'- {e}\n' for e in sort_lat(list(mixed.values()))]
out += ['## خامساً: الدراسات والبحوث الأجنبية', '']
out += [f'- {e}\n' for e in sort_lat(list(latin.values()))]
out += ['## سادساً: التقارير والوثائق المؤسسية', '']
insts = sort_lat(list(inst.values())) + [SISTANI]
out += [f'- {e}\n' for e in insts]
open('manuscript/06-bibliography.md', 'w', encoding='utf8').write('\n'.join(out))
print('imam', len(imam), 'other', len(oth), 'arabic', len(arabic), 'latin', len(latin), 'inst', len(inst), file=sys.stderr)
