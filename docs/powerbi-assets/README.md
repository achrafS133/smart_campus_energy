# Power BI — fonds de page CAMPUS Ω

Assets pour les arrière-plans de canevas Power BI Desktop (thème clair jury).

| Fichier | Page | Motif distinctif |
|---------|------|------------------|
| `bg-executive.png` | Executive / Synthèse | Cercles concentriques (radar), vagues |
| `bg-mlops.png` | MLOps / Modèles | Graphe de nœuds (réseau ML) |
| `bg-drift.png` | Drift / PSI | Mini barres + vagues (distribution) |
| `bg-iot.png` | IoT / API / Prometheus | Icône signal sans fil |

## Spécifications

- **Dimensions** : 1920 × 1080 px (16:9)
- **Format** : PNG RGB
- **Palette** : navy dense `#003366` → `#001C3A`, accents teal `#0096A0` / `#40B4C8`
- **Usage** : Format page → Arrière-plan du canevas → Image → **Transparence 88 %**
  (cf. [`docs/powerbi-theme-apply.md`](../powerbi-theme-apply.md))

Les PNG sont volontairement **sombres** : à 88 % de transparence ils s'atténuent vers
`#E6EBF0` / `#E8EEF4`, laissant les cartes blanches lisibles.

## Application manuelle

1. Ouvrir `campus_energy_CLEAN.pbix` (ne pas repacker en script).
2. Appliquer le thème `docs/powerbi-theme-campus-omega.json`.
3. Par page : clic dans le vide → Format page → Canvas background → Image → choisir le PNG ci-dessus.
4. Enregistrer sous `campus_energy_JURY_MANUAL.pbix`.

Guide complet : [`docs/powerbi-theme-apply.md`](../powerbi-theme-apply.md).
