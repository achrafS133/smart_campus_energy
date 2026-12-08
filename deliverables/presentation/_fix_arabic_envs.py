import re
from pathlib import Path

p = Path(__file__).with_name("Fiche_Features_Metriques_Modeles_FR_AR.tex")
text = p.read_text(encoding="utf-8")
pat = re.compile(r"\\begin\{arabic\}(.*?)\\end\{arabic\}", re.DOTALL)
new, n = pat.subn(r"\\textarabic{\1}", text)
p.write_text(new, encoding="utf-8")
print("replacements", n)
print("remaining begin arabic", new.count(r"\begin{arabic}"))
print("textarabic count", new.count(r"\textarabic{"))
