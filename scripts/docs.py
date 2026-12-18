"""Publications officielles des sociétés cotées, relevées sur brvm.org :
- rapports (rapports d'activité, états financiers, rapports annuels) : /fr/rapports-societe-cotes/<société>
- annonces (communiqués, convocations d'AG, changements de dirigeants, franchissements de seuil, notations)
Écrit docs.json : {"t": horodatage, "s": {TICKER: [[date, titre, url, type], ...]}}.
Usage : python3 -I docs.py <fichier de sortie>. Bibliothèque standard uniquement."""
import json, re, html, sys, time, random, urllib.request
from datetime import datetime, timezone

OUT = sys.argv[1] if len(sys.argv) > 1 else 'docs.json'
UA = {'User-Agent': 'brvm-app/1.0 (+https://github.com)'}
B = 'https://www.brvm.org'
# ticker -> (page rapports, libellés de l'émetteur dans les annonces)
E = {
 'ABJC': ('servair-abidjan-ci', 'SERVAIR ABIDJAN CI'), 'BBGC': ('bbgci', 'BBGCI'), 'BICB': ('biic', 'BIIC'),
 'BICC': ('bici-ci', 'BICI CI'), 'BNBC': ('bernabe-ci', 'BERNABE CI'), 'BOAB': ('bank-africa-bn', 'BANK OF AFRICA BN'),
 'BOABF': ('bank-africa-bf', 'BANK OF AFRICA BF'), 'BOAC': ('bank-africa-ci', 'BANK OF AFRICA CI'),
 'BOAM': ('bank-africa-ml', 'BANK OF AFRICA ML'), 'BOAN': ('bank-africa-ng', 'BANK OF AFRICA NG'),
 'BOAS': ('bank-africa-sn', 'BANK OF AFRICA SN'), 'CABC': ('sicable', 'SICABLE'), 'CBIBF': ('coris-bank-international', 'CORIS BANK INTERNATIONAL'),
 'CFAC': ('cfao-motors-ci', 'CFAO MOTORS CI'), 'CIEC': ('cie-ci', 'CIE CI'), 'ECOC': ('ecobank-ci', 'ECOBANK CI'),
 'ETIT': ('ecobank-tg', 'ECOBANK TG'), 'FTSC': ('filtisac-ci', 'FILTISAC CI'), 'LNBB': ('lnb', 'LNB'),
 'NEIC': ('nei-ceda-ci', 'NEI-CEDA CI'), 'NSBC': ('nsbc', 'NSBC'), 'NTLC': ('nestle-ci', 'NESTLE CI'),
 'ONTBF': ('onatel-bf', 'ONATEL BF'), 'ORAC': ('orange-ci', 'ORANGE CI'), 'ORGT': ('oragroup', 'ORAGROUP'),
 'PALC': ('palm-ci', 'PALM CI'), 'PRSC': ('tractafric-ci', 'TRACTAFRIC CI'), 'SAFC': ('safca-ci', 'SAFCA CI'),
 'SCRC': ('sucrivoire', 'SUCRIVOIRE'), 'SDCC': ('sodeci', 'SODECI'), 'SDSC': ('bollore-transport-logistics', 'BOLLORE TRANSPORT & LOGISTICS'),
 'SEMC': ('crown-siem-ci', 'CROWN SIEM CI'), 'SGBC': ('sgci', 'SGCI'), 'SHEC': ('vivo-energy-ci', 'VIVO ENERGY CI'),
 'SIBC': ('sib', 'SIB'), 'SICC': ('sicor', 'SICOR'), 'SIVC': ('air-liquide-ci', 'AIR LIQUIDE CI'), 'SLBC': ('solibra', 'SOLIBRA'),
 'SMBC': ('smb', 'SMB'), 'SNTS': ('sonatel', 'SONATEL'), 'SOGC': ('sogb', 'SOGB'), 'SPHC': ('saph-ci', 'SAPH CI'),
 'STAC': ('setao-ci', 'SETAO CI'), 'STBC': ('sitab', 'SITAB'), 'TTLC': ('total', 'TOTAL'),
 'TTLS': ('totalenergies-marketing-sn', 'TOTALENERGIES MARKETING SN|TOTAL SENEGAL S.A.'), 'UNLC': ('unilever-ci', 'UNILEVER CI'),
 'UNXC': ('uniwax-ci', 'UNIWAX CI'),
}
LAB = {l: t for t, (_, ls) in E.items() for l in ls.split('|')}
ANN = [('communiques', 'Communiqué'), ('convocations-assemblees-generales', 'Assemblée générale'),
       ('changements-de-dirigeants', 'Dirigeants'), ('franchissements-de-seuil', 'Actionnariat'),
       ('projets-de-resolution', 'Assemblée générale'), ('notations-financieres', 'Notation')]

def get(u, t=40):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r:
                return r.read().decode('utf-8', 'ignore')
        except Exception:
            if k == 2: raise
            time.sleep(2)

def txt(x): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', x))).strip()

def fdate(u):
    m = re.search(r'/(20\d\d)(\d\d)(\d\d)_', u)
    return f'{m.group(1)}-{m.group(2)}-{m.group(3)}' if m else ''

def kind(ti):
    if re.search(r'etats? financiers|états? financiers|commissaires aux comptes|CAC', ti, re.I): return 'États financiers'
    if re.search(r'rapport annuel|rapport d.activit[ée]s annuel', ti, re.I): return 'Rapport annuel'
    if re.search(r'semestr|trimestr', ti, re.I): return 'Rapport d’activité'
    return 'Rapport'

def rapports(t, slug):
    s = get(f'{B}/fr/rapports-societe-cotes/{slug}')
    out = []
    for r in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S):
        h = re.search(r'href="([^"]+\.pdf)"', r, re.I); ti = re.search(r'<strong>(.*?)</strong>', r, re.S)
        if not h or not ti: continue
        u = html.unescape(h.group(1)); d = fdate(u)
        if d: out.append([d, txt(ti.group(1)), u, kind(txt(ti.group(1)))])
    return out

def annonces(path, k, pages=2):
    out, firsts = [], set()
    for p in range(pages):
        rows = []
        for _ in range(8):  # le site sert parfois une page en cache : on réessaie
            s = get(f'{B}/fr/emetteurs/type-annonces/{path}?page={p}&r={random.randint(1, 10**9)}')
            rows = re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S)
            rows = [r for r in rows if 'og-group-ref' in r and '.pdf' in r.lower()]
            if rows and (p == 0 or rows[0] not in firsts): break
            rows = []; time.sleep(1.5)
        if not rows: break
        firsts.add(rows[0])
        for r in rows:
            em = re.search(r'og-group-ref"\s*>(.*?)</td>', r, re.S); ti = re.search(r'views-field-title"\s*>(.*?)</td>', r, re.S)
            dt = re.search(r'content="(\d{4}-\d\d-\d\d)', r); h = re.search(r'href="([^"]+\.pdf)"', r, re.I)
            if not (em and ti and h): continue
            t = LAB.get(txt(em.group(1)))
            if t: out.append((t, [dt.group(1) if dt else fdate(h.group(1)), txt(ti.group(1)), html.unescape(h.group(1)), k]))
    return out

def main():
    S = {t: [] for t in E}; n = 0
    for t, (slug, _) in E.items():
        try:
            S[t] += rapports(t, slug); n += 1
        except Exception as ex:
            print(' rapports', t, 'échec', repr(ex)[:80])
        time.sleep(0.4)
    a = 0
    for path, k in ANN:
        try:
            for t, row in annonces(path, k): S[t].append(row); a += 1
        except Exception as ex:
            print(' annonces', path, 'échec', repr(ex)[:80])
    for t in S:
        seen, L = set(), []
        for x in sorted(S[t], key=lambda x: x[0], reverse=True):
            if x[2] in seen: continue
            seen.add(x[2]); L.append(x)
        S[t] = L[:12]
    tot = sum(len(v) for v in S.values())
    if tot < 50:
        print('Publications : trop peu de résultats (', tot, '), fichier non modifié'); return
    json.dump({'t': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'src': 'brvm.org', 's': S},
              open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('Publications officielles :', n, 'pages rapports,', a, 'annonces,', tot, 'documents retenus')

if __name__ == '__main__':
    main()
