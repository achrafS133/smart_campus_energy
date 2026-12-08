# Aperçu PDF LaTeX (agent + navigateur)

Workflow pour prévisualiser les PDF du mémoire dans le **navigateur MCP Cursor** (`cursor-ide-browser`) et dans l’éditeur.

## Pourquoi pas `file://` ?

Le navigateur intégré de l’agent **bloque les URLs `file://`** pour des raisons de sécurité.  
Il faut servir les PDF via **HTTP local** (`http://127.0.0.1:8765/...`).

## Workflow agent (recommandé)

1. **Compiler + ouvrir** :

   Depuis la **racine du repo** :
   
   `powershell
   powershell -File scripts/preview_pdf.ps1 -Rapport
   `
   
   Depuis **latex_report/** :
   
   `powershell
   powershell -File preview_pdf.ps1 -Rapport
   `
   
   
   Autres cibles (racine ou latex_report/, même wrapper) :
   - **Page de garde seule** (1 page) :
     ```powershell
     powershell -File scripts/preview_pdf.ps1 -Compile
     ```
   - **Page de garde + dédicace** (2 pages — page 1 = couverture, page 2 = dédicace) :
     ```powershell
     powershell -File scripts/preview_pdf.ps1 -FrontMatter
     ```
   Ou manuellement :
   ```powershell
   cd latex_report
   pdflatex -interaction=nonstopmode preview_dedicace.tex
   powershell -File ../scripts/preview_pdf.ps1 -PdfPath latex_report/preview_dedicace.pdf -OpenBrowser
   ```
2. **Sans recompilation** si le PDF existe déjà :
   ```powershell
   powershell -File scripts/preview_pdf.ps1
   powershell -File scripts/preview_pdf.ps1 -PdfPath latex_report/preview_dedicace.pdf -OpenBrowser
   ```
3. **Ouvrir dans le navigateur MCP** (meilleur rendu avec PDF.js) :
   ```
   http://127.0.0.1:8765/preview/pdf-viewer.html?pdf=preview_cover.pdf
   http://127.0.0.1:8765/preview/pdf-viewer.html?pdf=preview_dedicace.pdf
   ```
   Autres PDF sous `latex_report/` :
   ```powershell
   powershell -File scripts/preview_pdf.ps1 -PdfPath latex_report/main.pdf
   ```
   Puis : `http://127.0.0.1:8765/preview/pdf-viewer.html?pdf=main.pdf`

4. **Capture visuelle** : `browser_take_screenshot` une fois la page chargée.

5. **Arrêter le serveur** :
   ```powershell
   powershell -File scripts/stop_pdf_server.ps1
   ```

## URLs utiles

| Ressource | URL |
|-----------|-----|
| Viewer PDF.js (page de garde) | `http://127.0.0.1:8765/preview/pdf-viewer.html?pdf=preview_cover.pdf` |
| Viewer PDF.js (garde + dédicace) | `http://127.0.0.1:8765/preview/pdf-viewer.html?pdf=preview_dedicace.pdf` |
| PDF direct (garde) | `http://127.0.0.1:8765/preview_cover.pdf` |
| PDF direct (garde + dédicace) | `http://127.0.0.1:8765/preview_dedicace.pdf` |
| Mémoire complet | `http://127.0.0.1:8765/preview/pdf-viewer.html?pdf=main.pdf` |

Port par défaut : **8765** (racine HTTP = dossier `latex_report/`).

## Visualisation manuelle dans Cursor / VS Code

Extension recommandée (voir `.vscode/extensions.json`) :

- **vscode-pdf** (`tomoki1207.pdf`) — ouvrir un `.pdf` dans un onglet éditeur.

Installation : palette de commandes → **Extensions: Show Recommended Extensions** → installer *vscode-pdf*.

Alternative LaTeX : **LaTeX Workshop** (`james-yu.latex-workshop`) pour compiler + PDF interne.

## Repli PNG (sans navigateur)

Si le serveur ou le MCP browser échoue, convertir la première page en PNG avec PyMuPDF :

```powershell
pip install pymupdf
python -c "import fitz; d=fitz.open('latex_report/preview_cover.pdf'); d[0].get_pixmap(dpi=150).save('latex_report/preview_cover_page1.png')"
```

L’agent peut ensuite lire l’image PNG directement.

Dépendance optionnelle : `latex_report/requirements-preview.txt`.
