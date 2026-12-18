# Note d'architecture · BRVM Graphiques

## Aujourd'hui (v6, déc. 2026)

```
 brvm.org / Sikafinance / BOC (PDF)            Google Actualités
            │                                          │
  ┌─────────┴───────────┐                   ┌──────────┴─────────┐
  │ Construction (soir) │                   │ GitHub Actions     │
  │ update.py, divs.py, │                   │ scripts/live.py    │
  │ docs.py, build.py   │                   │ (toutes les 15 min)│
  └─────────┬───────────┘                   └──────────┬─────────┘
            │ index.html, data/*.json, logos            │ live.json, news.json
            ▼                                           ▼
     GitHub Pages (ce dépôt, branche main) ──► navigateur / PWA
                                               (service worker, IndexedDB, localStorage)
```

- 100 % statique : pas de serveur applicatif, pas de compte, pas de donnée personnelle hors de l'appareil (favoris, alertes, journal d'erreurs restent en local).
- Les cours sont différés (relevés brvm.org) ; l'app ne transmet aucun ordre.

## Points d'extension (phase 2)

### 1. Connecteur de flux officiel
- Remplacer les relevés HTML par un flux licencié (BRVM / DC-BR ou SGI) derrière un **adaptateur unique** qui produit les formats déjà consommés par la page : `data/<TICKER>.json` (`[date,o,h,l,c,v]`), `live.json` (`{d,h,st,q:{TICKER:[cours,var%,volume,ouverture]}}`), `intraday.json`.
- Garder le contrat de fichiers comme interface : la page ne connaît pas la source. `DATAV` (empreinte des données) continue d'invalider le cache IndexedDB.
- Le flux temps réel éventuel passe par un relais (Worker / fonction serverless) qui détient la clé de licence ; jamais de clé dans la page.

### 2. Conformité et diffusion UEMOA
- Droits de rediffusion : un flux temps réel ou un carnet d'ordres suppose un contrat de diffusion de données de marché (BRVM) ; sans contrat, rester en différé et le dire à l'écran (déjà le cas).
- Régulateur : AMF-UMOA (ex-CREPMF). Tant que l'app fournit de l'information et des calculs sans recommandation personnalisée ni réception d'ordres, elle reste hors du conseil en investissement : bandeau « hors conseil » sur chaque écran clé, alertes présentées comme signaux techniques.
- Données personnelles : si des comptes utilisateurs apparaissent (portefeuille SGI), appliquer les lois nationales de protection des données (ex. loi ivoirienne 2013-450, autorités ARTCI, CDP Sénégal, CIL Burkina) : consentement, hébergement, durée de conservation.
- Journal d'erreurs : aujourd'hui local ; un envoi serveur futur devra rester anonyme (pas d'identifiant, pas de portefeuille) et être annoncé.

### 3. Séparation stricte lecture / analyse et exécution d'ordres
- **Lecture / analyse** (cette app) : données publiques, calculs locaux, aucun secret, aucune action irréversible. Peut rester statique.
- **Exécution** (hors de ce dépôt) : uniquement chez une SGI agréée, via son API ou son interface, avec authentification forte. L'app pourra au plus ouvrir l'application de la SGI (lien profond) avec le ticker pré-rempli, sans transmettre d'ordre elle-même.
- Portefeuille Coris Bourse (souhait exprimé) : module de **lecture seule** séparé (jeton OAuth en lecture, stocké côté relais, jamais dans le localStorage), affichage des positions dans l'app ; aucune écriture.
- Code : modules distincts (`read/` et un éventuel `broker-link/`), revues séparées, aucune dépendance de la partie lecture vers la partie exécution.

### 4. Autres extensions prévues
- Notifications d'alertes app fermée : nécessite un serveur Web Push (abonnements + vérification des règles côté serveur).
- Historique ajusté des dividendes complet (tous les versements, acomptes inclus) si une source officielle exhaustive est disponible.
- Remontée optionnelle du journal d'erreurs (endpoint anonyme).
