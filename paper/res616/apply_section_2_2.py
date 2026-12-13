"""
Applies the revised Section 2.2 (commercial prototype) to a copy of the RES616 Assessment 1 plan; the original is untouched.

    paper/.docenv/bin/python paper/res616/apply_section_2_2.py   ->  paper/res616/RES616_A1_Research_Leadership_Plan_Plabon_Saha_v2.docx
"""
import os, copy, struct, docx
from docx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.expanduser("~/Downloads/RES616_A1_Research_Leadership_Plan_Plabon_Saha.docx")
OUT = f"{HERE}/RES616_A1_Research_Leadership_Plan_Plabon_Saha_v2.docx"
d = docx.Document(SRC); P = d.paragraphs
find = lambda start: next(p for p in P if p.text.startswith(start))


def set_text(p, text):
    p.runs[0].text = text
    for r in p.runs[1:]: r._r.getparent().remove(r._r)


def swap(p, old, new):
    r = next(r for r in p.runs if old in r.text); r.text = r.text.replace(old, new)


before = sum(len(x.text.split()) for x in P)
set_text(find("2.2 Industry-Based Leadership"), "2.2 Industry-Based Leadership: Prototyping Commercialisation")
set_text(find("Industry leadership here means"),
         "Industry leadership here means leading commercialisation through Void Studio. A prototype is a “preliminary "
         "model used to test a concept or process”, at low or high fidelity (Lal, 2026, slide 3). I prototype "
         "the commercial offer (Figure 4): paper strategies, then an API mock-up, then a working pilot. Each stage shifts "
         "me from building towards delegating.")
set_text(find("Prototyping my industry leadership role"), "Prototyping the commercial offer at rising fidelity")
swap(find("Design theory justifies"), "so roles can be tested cheaply", "so strategies can be tested cheaply")
swap(find("Goal 8 extends"), "next leadership prototype", "next commercial prototype")

# new Figure 4: replace the image data of the fourth picture and keep its width
pics = [p for p in P if p._p.findall(".//" + qn("a:blip"))]
pic = pics[3]; blip = pic._p.find(".//" + qn("a:blip"))
part = d.part.related_parts[blip.get(qn("r:embed"))]
data = open(f"{HERE}/fig4_commercial_prototype.png", "rb").read(); part._blob = data
w, h = struct.unpack(">II", data[16:24])
ext = pic._p.find(".//" + qn("wp:extent")); cy = int(int(ext.get("cx")) * h / w); ext.set("cy", str(cy))
for e in pic._p.iter(qn("a:ext")):
    if e.get("cy"): e.set("cy", str(cy))

# reference (APA 7), alphabetical: before Olsen
olsen = find("Olsen, A.")
new = copy.deepcopy(olsen._p); olsen._p.addprevious(new)
ref = docx.text.paragraph.Paragraph(new, olsen._parent)
rs = ref.runs
rs[0].text = "Lal, S. (2026). "
rs[1].text = "Week 3: Prototyping and testing for commercial development"
rs[2].text = " [Lecture slides]. RES616 Leading Research, Innovation and Commercialisation, Torrens University Australia."
for r in rs[3:]: r._r.getparent().remove(r._r)
d.save(OUT)
T = [p.text for p in docx.Document(OUT).paragraphs]; a, b = T.index("Introduction"), T.index("References")
old = docx.Document(SRC); To = [p.text for p in old.paragraphs]; ao, bo = To.index("Introduction"), To.index("References")
print("body words: original", sum(len(x.split()) for x in To[ao:bo]), "-> new", sum(len(x.split()) for x in T[a:b]))
print("saved", OUT)
