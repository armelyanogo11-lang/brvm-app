# BRVM Graphiques · passe v6 : UX mobile, fiabilité analytique, partage

Statut : implémenté et en ligne le 18 déc. 2026 (artifact + GitHub Pages). Aucun courtage : l'app reste un outil de lecture et d'analyse.

## 1. Plan d'exécution priorisé

| Priorité | Lot | Contenu | Statut |
|---|---|---|---|
| P1 · quick wins UI | Doublons | Une valeur en Favoris n'est plus répétée dans son secteur ; le secteur affiche « 12 · +2 ★ » | fait |
| P1 | Logos | 48 logos recadrés (marges vides rognées), centrés dans un cadre unique 216 × 160 (ratio 1,35), 5 % de marge, fond transparent sur plaque blanche ; repli automatique en pastille couleur du secteur si un fichier manque | fait |
| P1 | Avertissement | Bandeau « hors conseil en investissement » identique sur Marché (liste), Graphique, Screener, Comparer, Alertes, avec une phrase propre à l'écran | fait |
| P1 | Brut / ajusté | Fiche : tuiles « Cours bruts » + « Avec dividendes encaissés » (1A, 3A, 5A) et encadré « comment lire ces chiffres » (fenêtres, rendement, PER) ; screener : mesure « Cours bruts / Dividendes inclus » ; comparateur : case « Dividendes inclus » | fait |
| P2 · perf / cache | Historiques | Cache mémoire + IndexedDB versionné (voir § 2) ; requêtes simultanées mutualisées | fait |
| P2 | Indicateurs | Calcul uniquement des indicateurs affichés, mémoïsé (LRU 300 entrées), partagé entre graphique et alertes | fait |
| P2 | Graphique | Légende du réticule limitée à 1 mise à jour par image ; sous-graphiques RSI/MACD synchronisés seulement s'ils sont visibles ; « Tout » montre vraiment tout l'historique (minBarSpacing 0,05) | fait |
| P3 · PWA / partage | Liens | État de l'écran dans l'URL (voir § 3) + bouton Partager (partage natif ou copie du lien) | fait |
| P3 | Installation | Bouton « Installer » (invite Android/Chrome, consigne iPhone, lien vers la version installable depuis l'artifact) | fait |
| P3 | Journal | Journal d'erreurs local (30 entrées) + panneau « Diagnostic de l'app » | fait |
| P3 | Architecture | Note `docs/ARCHITECTURE.md` (phase 2 SGI / BRVM) | fait |

Mesures (Chromium, poste de test, BRVM Composite, 2 841 séances) : chargement de l'historique 384 ms par le réseau, 47 ms depuis IndexedDB ; bascule Jour ↔ Semaine avec 7 indicateurs ≈ 25 ms par rendu.

## 2. Clés de cache

| Couche | Emplacement | Clé | Valeur | Invalidation |
|---|---|---|---|---|
| Historique (session) | mémoire `cache[t]` | ticker | barres `{time,open,high,low,close,volume}` + séance du jour fusionnée (live.json) | rechargement de la page |
| Historique (persistant) | IndexedDB base `brvm` v1, magasin `bars` | `b:<TICKER>` | `{v: DATAV, a: lignes [date,o,h,l,c,v], at: horodatage}` | réutilisé sans réseau seulement si `v === DATAV` ; sinon réseau puis réécriture ; si le réseau échoue, l'ancienne copie sert de secours (signalé dans le journal) |
| Version des données | page (`DATAV`) | — | 10 premiers caractères du SHA-1 de tous les `data/*.json` de la construction (build.py) | change à chaque mise à jour nocturne des cours |
| Calculs | mémoire `IC` (Map LRU, 300 entrées) | `<TICKER>|<unité>|<brvm/perso>|<empreinte série>|<indicateur>[thème][continues]` | séries MM20, MM50, EMA20, Bollinger, RSI, MACD, volume coloré, bougies continues, agrégats semaine/mois | l'empreinte (`nb barres:1re date:dernière date:dernière clôture:dernier volume`) change dès qu'une séance ou un relevé live arrive |
| Fichiers | Service worker : caches `brvm-<stamp>` (page, lw.js, icônes), `brvm-data` (data/*.json), `brvm-fonts` | URL | réponse HTTP | page et données : réseau d'abord, copie locale hors ligne |
| Préférences | localStorage | `brvm.fav`, `brvm.cur`, `brvm.tf`, `brvm.per`, `brvm.ind`, `brvm.cont`, `brvm.scr`, `brvm.cmp`, `brvm.cmpp`, `brvm.cmpd` (nouveau : dividendes inclus), `brvm.alerts`, `brvm.alog`, `brvm.draw`, `brvm.custom`, `brvm-mode` | JSON | manuel |
| Journal | localStorage | `brvm.err` | 30 entrées `{at,k,m,s?,n?}` ; doublons consécutifs regroupés (`n`) | bouton « Effacer » |

Les indicateurs ne sont pas écrits dans IndexedDB : les recalculer sur 2 800 séances prend quelques millisecondes, moins que leur relecture et désérialisation. Le bouton « Vider le cache local » (Diagnostic) efface IndexedDB et la mémoire.

## 3. Paramètres d'URL partageables

Format : `#<écran>?<paramètres>` (dans le fragment, pour fonctionner aussi dans l'artifact). Les anciens liens `#SNTS`, `#screener`, `#comparer`, `#alertes` restent valides. Valeurs inconnues ignorées.

| Écran | Paramètre | Valeurs | Défaut |
|---|---|---|---|
| Graphique `#<TICKER>` | `tf` | `i` intraday, `d` jour, `w` semaine, `m` mois | préférence locale |
| | `p` | `1M 3M 6M YTD 1A 3A 5A Tout` | préférence locale |
| | `ty` | `c` bougies, `l` ligne | `c` |
| | `ind` | liste parmi `m20 m50 e20 bb vo rs mc` | préférence locale |
| | `ct` | `0` ouvertures réelles (absent = bougies continues) | continues |
| Comparer `#comparer` | `v` | jusqu'à 6 tickers ou indices, séparés par des virgules | liste locale |
| | `p` | `1M 3M 6M YTD 1A 3A 5A Tout` | `1A` |
| | `div` | `1` dividendes inclus | `0` |
| Screener `#screener` | `per` | `1S 1M 3M 6M YTD 1A 3A 5A` | `1A` |
| | `m` | `t` dividendes inclus (absent = cours bruts) | bruts |
| | `sec` | codes `TEL FIN CON DIS ENE IND PUB` | tous |
| | `pmin pmax vol yld pe` | nombres | vides |
| | `tri` | colonne `t p c ch y per av vv`, suffixe `-` = décroissant | `p-` |
| Alertes `#alertes` | `v` | ticker présélectionné | — |

Exemples : `#SNTS?tf=w&p=3A&ty=c&ind=m20,m50,rs` · `#comparer?v=SNTS,ORAC,BRVMC&p=3A&div=1` · `#screener?per=1A&m=t&sec=FIN,TEL&yld=6&tri=y-`.
Le bouton Partager construit toujours le lien sur `https://armelyanogo11-lang.github.io/brvm-app/` quand il est utilisé depuis l'artifact.

## 4. Définitions affichées (brut / ajusté)

- **Cours bruts** : dernier cours ÷ clôture de référence − 1. Référence = dernière séance au plus tard à la même date du calendrier 1, 3 ou 5 ans avant la dernière séance. Cours non ajustés des dividendes (corrigés des divisions du nominal, sauf exceptions de la NOTE).
- **Dividendes inclus** : (dernier cours + Σ dividendes nets payés entre la référence exclue et la dernière séance incluse) ÷ référence − 1, sans réinvestissement, par date de paiement, montants du Bulletin officiel de la cote (un versement par an, corrigé des divisions ; acomptes non comptés). Même règle dans build.py (`SUM[t].pt`, screener) et dans la page (fiche, comparateur).
- **Rendement net** : dernier dividende net ÷ dernier cours, seulement si payé depuis ≤ 400 jours.
- **PER** : dernier cours ÷ BNPA, BNPA = cours du BOC ÷ PER du BOC (dernier bulletin).
- Indices BRVM : indices de prix, toujours hors dividendes.

## 5. Fichiers impactés

Dans `/mnt/project-files/app-src/` (espace de construction, hors dépôt) :
- `template.html` : tout le front (CSS, bandeaux, liste, logos, perfs, screener, comparateur, cache, URL, installation, diagnostic). Sauvegarde : `template.v5-backup.html`.
- `build.py` : `DATAV` (empreinte des données) et `SUM[t].pt` (perf. dividendes inclus). Sauvegarde : `build.v5-backup.py`.
- `normalize_logos.py` (nouveau) : `logos-orig/` → `pwa-static/logos/` (originaux conservés dans `logos-orig/`).
- `pwa-static/logos/*.png` : 48 logos normalisés.

Dans ce dépôt (poussés par la construction nocturne) : `index.html`, `logos/*.png`, `sw.js`. Nouveaux : `docs/PLAN-V6.md`, `docs/ARCHITECTURE.md`.

## 6. Checklist de tests

Mobile (iPhone 13, 390 px) et bureau (1440 px), Chromium/Playwright, le 18 déc. 2026 :
- [x] Liste Marché : 50 lignes, aucun ticker en double ; Favoris en tête ; secteurs avec compteur « +n ★ ».
- [x] Bandeau hors conseil présent sur Marché, Graphique, Screener, Comparer, Alertes.
- [x] Logo manquant (404 simulé sur SNTS) : pastille couleur, entrée « logo » dans le journal, aucune erreur JS.
- [x] Grand historique (BRVMC, 2 841 séances, 7 indicateurs) : « Tout » affiche 2016 → 2026 ; bascule d'unité ≈ 25 ms ; rechargement servi par IndexedDB (47 ms contre 384 ms).
- [x] Liens : `#BRVMC?tf=w&p=3A&ind=m20,rs&ty=l`, `#comparer?v=SNTS,ORAC,brvmc,XXX&p=3A&div=1` (XXX ignoré, minuscules acceptées), `#screener?per=3A&m=t&sec=FIN,TEL&yld=5&tri=y-`, `#alertes?v=SGBC` restaurent l'état.
- [x] Cohérence : perf. dividendes inclus SNTS 3 ans = +158,65 % dans la fiche, le screener (build.py) et le comparateur.
- [x] Hors ligne (service worker actif, réseau coupé) : rechargement OK, titre déjà consulté affiché depuis le cache, titre jamais ouvert : message clair « pas encore enregistré sur cet appareil ».
- [x] Aucune erreur JS (pageerror) sur l'ensemble des parcours.
- [ ] À vérifier sur un vrai téléphone : invite d'installation Android, ajout à l'écran d'accueil iPhone, partage natif.
