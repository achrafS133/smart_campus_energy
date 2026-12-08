# Soutenance CAMPUS Ω — Reveal.js

Deck de soutenance PFE (UMI · UM6P) — jumeau numérique énergétique UM6P.

## Prérequis

- Node.js (pour `npx serve`) ou tout serveur HTTP statique
- Chrome / Edge pour l''export PDF

## Lancer la présentation

Depuis ce dossier (`deliverables/presentation/soutenance`) :

```bash
npx serve . -p 3456
```

Ouvrir [http://localhost:3456](http://localhost:3456) — navigation clavier Reveal.js (flèches, `F` plein écran, `S` speaker view).

Les chemins relatifs (`../../assets/...`) supposent que le serveur est lancé **depuis `soutenance/`** (racine du deck).

## Export PDF (Chrome)

1. Ouvrir le deck dans Chrome.
2. Ajouter `?print-pdf` à l''URL (ex. `http://localhost:3456/?print-pdf`).
3. **Imprimer** → Destination **Enregistrer au format PDF**.
4. Marges : aucune · Cocher **Graphiques d''arrière-plan**.

## Alternative Marp

Une version Markdown équivalente est fournie : [`soutenance-campus-omega.md`](./soutenance-campus-omega.md).

- Extension [Marp for VS Code](https://marketplace.visualstudio.com/items?itemName=marp-team.marp-vscode)
- CLI : `npx @marp-team/marp-cli soutenance-campus-omega.md -o soutenance-campus-omega.pdf`

## Fichiers

| Fichier | Rôle |
|---------|------|
| `index.html` | Deck Reveal.js 4.6.1 (11 slides) |
| `css/theme-campus-omega.css` | Thème UM6P / CAMPUS Ω |
| `soutenance-campus-omega.md` | Source Marp (même contenu) |
