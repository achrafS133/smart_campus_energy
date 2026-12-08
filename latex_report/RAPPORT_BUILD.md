# Workflow preview incrémental — Rapport PFE

Ce document décrit comment construire le mémoire **section par section**, avec un seul PDF de preview qui grandit à chaque étape (`preview_rapport.pdf`).

## Principe

Chaque nouvelle page ou section s’ajoute **par-dessus** ce qui existe déjà. À la fin, `preview_rapport.tex` doit refléter tout le front matter (puis le corps) de `main.tex`.

## Ordre des sections

| Étape | Fichier | Preview | main.tex |
|-------|---------|---------|----------|
| 1 | `chapters/00_cover.tex` | ✅ | ✅ |
| 2 | `chapters/01_dedicace.tex` | ✅ | ✅ |
| 3 | `chapters/02_remerciements.tex` | ⬜ | ⬜ |
| 4 | Résumé | ⬜ | inline |
| 5 | Abstract | ⬜ | inline |
| 6 | TOC + listes | ⬜ | inline |
| 7 | Liste des acronymes | ✅ | `chapters/04_acronyms.tex` |
| 8 | Introduction générale | ⬜ | inline |
| 9 | Chapitres 1–5 | ⬜ | `\input{...}` |
| 10 | Conclusion | ⬜ | ✅ |
| 11 | Bibliographie | ⬜ | ✅ |
| 12 | Annexes | ⬜ | ✅ |
| 13 | Signatures jury | ⬜ | inline |

Checklist détaillée : [`chapters/_ordre_rapport.md`](chapters/_ordre_rapport.md).

## Ajouter une nouvelle section (3 étapes)

1. **Créer** le fichier LaTeX, ex. `chapters/02_remerciements.tex`.
2. **Décommenter** la ligne correspondante dans `preview_rapport.tex`.
3. **Brancher** la même section dans `main.tex` (même ordre que le preview).

Ne pas réécrire les chapitres déjà validés — seulement ajouter.

## Commande unique (preview complet à ce jour)

Depuis la **racine du dépôt** :

```powershell
powershell -File scripts/preview_pdf.ps1 -Rapport
```

Depuis le dossier **latex_report/** :

`powershell
powershell -File preview_pdf.ps1 -Rapport
`

Équivalents :

- `-FrontMatter` — alias de `-Rapport`
- `-Compile` — compile aussi `preview_rapport.tex` (comportement par défaut)
- `-CoverOnly` — une seule page de garde (`preview_cover.pdf`)

Le script compile le PDF, affiche le **nombre de pages**, démarre le serveur local et ouvre le viewer dans le navigateur.

## Objectif final

Quand toutes les sections seront décommentées, `preview_rapport.tex` = front matter + corps de `main.tex`, et `preview_rapport.pdf` = aperçu fidèle du mémoire complet avant la compilation finale `main.tex`.
