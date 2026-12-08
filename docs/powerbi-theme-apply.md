# Power BI — Thème CAMPUS Ω (application manuelle)

> **Important** : ne pas éditer / repacker le `.pbix` en script.  
> Fichier de travail : **`campus_energy_CLEAN.pbix`**.  
> Contenu des pages (visuels, mesures) : voir [`powerbi-manual-build-SAFE.md`](./powerbi-manual-build-SAFE.md).

---

## Livrables (assets)

| Fichier | Rôle |
|---------|------|
| `docs/powerbi-theme-campus-omega.json` | Thème couleurs + polices + styles visuels |
| `docs/powerbi-assets/bg-executive.png` | Fond page Executive (1920×1080) |
| `docs/powerbi-assets/bg-mlops.png` | Fond page MLOps / MLflow |
| `docs/powerbi-assets/bg-drift.png` | Fond page Drift / PSI |
| `docs/powerbi-assets/bg-iot.png` | Fond page IoT / API / Prometheus |

---

## Palette canonique (source de vérité)

> Le livrable jury est **clair** (cartes blanches, fond très atténué) — **pas** sombre.  
> Toute autre palette dans les docs Power BI est **obsolète** : ce tableau et
> `docs/powerbi-theme-campus-omega.json` font foi.

| Rôle | Hex | Usage |
|------|-----|-------|
| Primary / navy | `#003366` | Titres, valeurs callout, en-têtes de tableau, `tableAccent` |
| Teal énergie | `#0096A0` | Bordures de cartes, 2ᵉ série, accent |
| Cyan | `#40B4C8` | 3ᵉ série, courbes secondaires |
| Fond visuel | `#FFFFFF` | Cartes / graphiques (transparence 0–8 %) |
| Fond neutre | `#E8EEF4` | Lignes de total, quadrillage, zones mortes |
| Bordure | `#D0DCE8` | Contour des visuels |
| Texte principal | `#1A1A1A` | Valeurs de tableau |
| Texte secondaire | `#5A6A7A` | Labels d'axe, légendes, catégories |
| **Status — bon** | `#1E8449` | WAPE ≤ 5 %, PSI < 0,10 |
| **Status — moyen** | `#E67E22` | WAPE 5–8 %, PSI 0,10–0,25 |
| **Status — mauvais** | `#C0392B` | WAPE > 8 %, PSI > 0,25 |

**Pourquoi clair et pas sombre** : contraste sur fond blanc — `#1E8449` = 4,7:1 et
`#C0392B` = 5,4:1 (lisibles), alors que l'ancien vert `#2ECC71` tombe à **2,1:1**
(illisible en texte, délavé au vidéoprojecteur et à l'impression PDF).

⚠️ `#E67E22` = 2,9:1 sur blanc → réservé aux **remplissages** (jauge, barre, pastille).
Ne pas l'utiliser en petit texte ; pour un libellé « moyen », écrire en `#1A1A1A`
et porter la couleur sur la pastille/le fond.

**Darija tip** : *Thème clair. Ila lqiti `#1a1a2e` wla `#2ECC71` f chi doc, hadak qdim — tbe3 had tableau.*

---

## 1. Ouvrir le fichier propre

1. Power BI Desktop → **Fichier → Ouvrir**  
2. `C:\Users\MSI\Desktop\PFE_IDEA\campus_energy_CLEAN.pbix`  
3. Rafraîchir les données si besoin (`data/powerbi_exports/`) — détails dans le guide SAFE.

**Darija tip** : *khdm ghir 3la CLEAN.pbix — mat7ellch les fichiers JURY / COMPLETE (corrompus).*

---

## 2. Appliquer le thème JSON

1. Ruban **Affichage** (*View*) → **Thèmes** (*Themes*)  
2. **Parcourir les thèmes** (*Browse for themes*)  
3. Sélectionner :  
   `C:\Users\MSI\Desktop\PFE_IDEA\docs\powerbi-theme-campus-omega.json`  
4. Les cartes / graphiques / tableaux prennent navy + teal + Segoe UI.

**Darija tip** : *View → Themes → Browse → choisit le JSON. Marra wa7da, kol les pages kayakhdou le thème.*

---

## 3. Fond de page (canvas background)

Pour **chaque page** :

1. Clic dans le **vide** du canevas (pas sur un visuel)  
2. Volet **Format de la page** (*Format page*) → **Arrière-plan du canevas** (*Canvas background*)  
3. **Image** → Parcourir → choisir le PNG ci-dessous · **Ajustement** = *Ajuster* (`Fit`)  
4. **Transparence** : **85–90 %** — recommandé **88 %**  
   - Les PNG sont en navy dense ; à 88 % ils virent à `#E6EBF0`, soit le gris-bleu
     `#E8EEF4` du thème → les cartes blanches ressortent proprement.  
   - À 75 % le fond redevient franchement bleu (`#C7D2DD`) et écrase les cartes.  
   - Au-delà de 92 % le motif disparaît complètement.  
5. **Ne pas** mettre de couleur de page sombre (`#003366`, `#001C3A`, `#1a1a2e`) :
   le livrable est clair et le thème suppose des visuels blancs sur fond atténué.
   Si un fond de page uni est souhaité, utiliser `#F4F7FA`.

### Mapping page → image

| Page (nom suggéré) | Image |
|--------------------|--------|
| Executive / Synthèse | `docs/powerbi-assets/bg-executive.png` |
| MLOps / Modèles | `docs/powerbi-assets/bg-mlops.png` |
| Drift / PSI | `docs/powerbi-assets/bg-drift.png` |
| IoT / API / Observabilité | `docs/powerbi-assets/bg-iot.png` |

**Darija tip** : *klik f lkhawa dyal page → Format page → Canvas background → Image → transparency ~75%. Kol page b bg dyalha.*

---

## 4. Cartes KPI (look jury)

Après le thème :

- **Titre** : court (`WAPE Production`, `PSI Max`, `Charge kW`) — police Segoe UI Semibold, navy  
- **Valeur callout** : grande, navy `#003366`  
- **Fond carte** : blanc, transparence 0–5 %  
- **Bordure** : teal `#0096A0`, coins ~4 px  
- Éviter les ombres / glow / violet

Texte libre titre de page (textbox) : **navy `#003366`** en Segoe UI Semibold.
(Le fond de page à 88 % de transparence est clair — du texte blanc y serait illisible.)

### 4.1 Couleurs de status (jauges + mise en forme conditionnelle)

Power BI ne prend pas les seuils depuis le thème : à saisir **à la main** par visuel.

**Jauge WAPE** — Min `0` · Max `10` · Cible `5`

| Plage | Couleur |
|-------|---------|
| 0 – 5 | `#1E8449` (bon — WAPE production = 2,07 %) |
| 5 – 8 | `#E67E22` |
| 8 – 10 | `#C0392B` |

**Jauge PSI** — Min `0` · Max `8` (replay IoT) ou `1` (baseline)

| Plage | Couleur |
|-------|---------|
| 0 – 0,10 | `#1E8449` (aucune dérive) |
| 0,10 – 0,25 | `#E67E22` (modérée) |
| > 0,25 | `#C0392B` (significative) |

Seuils PSI = ceux de l'API `GET /drift`. Le PSI max ~6,97 observé en replay tombe
donc en rouge : **c'est le signal attendu**, pas une panne (cf. narratif jury).

**Mise en forme conditionnelle d'un tableau** (ex. `drift_features[status]`) :
clic droit sur la colonne → *Mise en forme conditionnelle* → *Couleur d'arrière-plan*
→ *Règles*, en reprenant les trois hex ci-dessus. Garder la police en `#1A1A1A`.

---

## 5. Logos (bandeau titre) — optionnel

Logos déjà dans le repo :

| Asset | Chemin |
|-------|--------|
| UM6P (PNG) | `latex_report/figures/logo-um6p.png` |
| UM6P (variante) | `latex_report/figures/um6p_logo.png` |
| UMI | `latex_report/figures/logo-umi.png` / `logo-umi-full.png` |
| Marques SVG | `apps/command-center/public/assets/logos/um6p-mark.svg`, `umi-mark.svg` |

**Placement recommandé** :

1. Page Executive → **Insérer → Image**  
2. Coin **haut gauche** : logo UM6P (hauteur ~40–56 px)  
3. Optionnel haut droite : logo UMI / école  
4. Textbox à côté : `CAMPUS Ω — Prévision énergétique UM6P` en **navy `#003366`**  
5. Réserver la bande haute (~72 px) au bandeau titre — pas de visuel dedans  
6. Logos : préférer une variante **sombre/couleur** (le fond atténué est clair) —
   un logo blanc disparaîtrait

Ne pas coller de gros logos au centre : laisser la place aux KPI.

---

## 6. Enregistrer le livrable jury

**Fichier → Enregistrer sous** :

`C:\Users\MSI\Desktop\PFE_IDEA\campus_energy_JURY_MANUAL.pbix`

Garder `campus_energy_CLEAN.pbix` intact comme point de départ.

**Darija tip** : *Save As → `campus_energy_JURY_MANUAL.pbix`. CLEAN kaybqa clean.*

---

## 7. Contenu des pages (rappel)

Ce guide = **look** (thème + fonds).  
Pour construire / compléter les pages (mesures DAX, pages MLOps / Drift / IoT) :

→ **[`docs/powerbi-manual-build-SAFE.md`](./powerbi-manual-build-SAFE.md)**

Ne pas utiliser les scripts d’injection / rebuild `.pbix` (corruption Desktop).

---

## Checklist rapide jury

- [ ] Ouvert depuis `campus_energy_CLEAN.pbix`  
- [ ] Thème `powerbi-theme-campus-omega.json` appliqué  
- [ ] 4 fonds page + transparence **88 %** (aucune couleur de page sombre)  
- [ ] Logos UM6P (optionnel) en bandeau, variante sombre  
- [ ] Cartes lisibles (blanc + bordure teal)  
- [ ] Jauges WAPE / PSI aux hex `#1E8449` / `#E67E22` / `#C0392B`  
- [ ] Aucun `#1a1a2e` / `#2ECC71` / `#E74C3C` restant dans le rapport  
- [ ] Sauvé en `campus_energy_JURY_MANUAL.pbix`  
- [ ] Aucun repack script du `.pbix`
