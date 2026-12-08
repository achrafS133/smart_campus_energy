"""Replace \\textarabic{...} with {\\arabicfont ...} using brace matching."""
from pathlib import Path

p = Path(__file__).with_name("Fiche_Features_Metriques_Modeles_FR_AR.tex")
text = p.read_text(encoding="utf-8")
needle = r"\textarabic{"
out = []
i = 0
n = 0
while True:
    j = text.find(needle, i)
    if j < 0:
        out.append(text[i:])
        break
    out.append(text[i:j])
    k = j + len(needle)
    depth = 1
    while k < len(text) and depth:
        if text[k] == "{":
            depth += 1
        elif text[k] == "}":
            depth -= 1
        k += 1
    inner = text[j + len(needle) : k - 1]
    out.append("{\\arabicfont " + inner + "}")
    n += 1
    i = k
new = "".join(out)
p.write_text(new, encoding="utf-8")
print("replacements", n)
print("remaining textarabic", new.count(r"\textarabic"))
