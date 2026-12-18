"""Cours en séance (brvm.org) et actualités (Google Actualités, brvm.org) pour l'app BRVM.
Écrit live.json, intraday.json (relevés des 5 dernières séances), news.json et docs.json (publications
officielles brvm.org, une fois toutes les 6 h) à la racine du dépôt. Lancé toutes les 10 min par GitHub Actions.
Bibliothèque standard uniquement."""
import json, re, html, os, sys, time, urllib.request, urllib.parse, email.utils
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW = datetime.now(timezone.utc)
UA = {'User-Agent': 'brvm-app/1.0 (+https://github.com)'}
LOG = []

def P(*a):
    s = ' '.join(str(x) for x in a); LOG.append(s); print(s, flush=True)

def get(u, t=30):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r:
        return r.read().decode('utf-8', 'ignore')

def num(x):
    x = str(x).replace('\xa0', '').replace(' ', '').replace(',', '.').replace('%', '')
    try:
        v = float(x); return int(v) if v == int(v) else round(v, 2)
    except ValueError:
        return None

def cells(s):
    for r in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S):
        yield [html.unescape(re.sub(r'<[^>]+>', '', c)).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r, re.S)]

MOIS = {m: i + 1 for i, m in enumerate(['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août',
                                         'septembre', 'octobre', 'novembre', 'décembre'])}

# ---------------- cours ----------------
def quotes():
    s = get('https://www.brvm.org/fr/cours-actions/0')
    txt = html.unescape(re.sub(r'<[^>]+>', ' ', s))
    m = re.search(r'Dernière mise à jour\s*:\s*\w+,\s*(\d{1,2})\s+(\w+),\s*(\d{4})\s*-\s*(\d{1,2}):(\d{2})', txt)
    if not m:
        raise RuntimeError('date de mise à jour introuvable')
    d = date(int(m.group(3)), MOIS[m.group(2).lower()], int(m.group(1))).isoformat()
    hm = f'{int(m.group(4)):02d}:{m.group(5)}'
    st = 'ouverte' if re.search(r'Séance\s+ouverte', txt, re.I) else 'fermée' if re.search(r'Séance\s+fermée', txt, re.I) else ''
    q = {}
    for c in cells(s):
        if len(c) == 7 and re.fullmatch(r'[A-Z]{3,6}', c[0]):
            v, o, cl, var = num(c[2]), num(c[4]), num(c[5]), num(c[6])
            if cl is None: continue
            q[c[0]] = [cl, var, v or 0, o or cl]
    s = get('https://www.brvm.org/fr/indices')
    for c in cells(s):
        if len(c) == 5 and c[0] in ('BRVM-30', 'BRVM - COMPOSITE'):
            pv, cl = num(c[1]), num(c[2])
            if cl is None or not pv: continue
            q['BRVM30' if c[0] == 'BRVM-30' else 'BRVMC'] = [cl, round((cl / pv - 1) * 100, 2), 0, pv]
    return {'t': NOW.strftime('%Y-%m-%dT%H:%M:%SZ'), 'd': d, 'h': hm, 'st': st, 'src': 'brvm.org', 'q': q}

# ---------------- actualités ----------------
Q = {
 'ABJC': ('"Servair Abidjan"', r'servair'), 'BBGC': ('"Bridge Bank"', r'bridge bank'),
 'BICB': ('"BIIC" Bénin', r'\bbiic\b'), 'BICC': ('"BICI" Côte d\'Ivoire', r'\bbici'),
 'BNBC': ('"Bernabé" Côte d\'Ivoire', r'bernab'), 'BOAB': ('"Bank of Africa Bénin" OR "BOA Bénin"', r'(bank of africa|boa).{0,4}b[ée]nin'),
 'BOABF': ('"Bank of Africa Burkina" OR "BOA Burkina"', r'(bank of africa|boa).{0,4}burkina'),
 'BOAC': ('"Bank of Africa Côte d\'Ivoire" OR "BOA Côte d\'Ivoire"', r'(bank of africa|boa).{0,4}c[ôo]te'),
 'BOAM': ('"Bank of Africa Mali" OR "BOA Mali"', r'(bank of africa|boa).{0,4}mali'),
 'BOAN': ('"Bank of Africa Niger" OR "BOA Niger"', r'(bank of africa|boa).{0,4}niger'),
 'BOAS': ('"Bank of Africa Sénégal" OR "BOA Sénégal"', r'(bank of africa|boa).{0,4}s[ée]n[ée]gal'),
 'CABC': ('"Sicable"', r'sicable'), 'CBIBF': ('"Coris Bank"', r'coris'), 'CFAC': ('"CFAO Motors" OR "CFAO Côte d\'Ivoire"', r'cfao'),
 'CIEC': ('"Compagnie Ivoirienne d\'Electricité" OR "CIE" BRVM', r'\bcie\b|compagnie ivoirienne d.électricité'),
 'ECOC': ('"Ecobank Côte d\'Ivoire"', r'ecobank'), 'ETIT': ('"Ecobank Transnational" OR "ETI" Ecobank', r'ecobank|\beti\b'),
 'FTSC': ('"Filtisac"', r'filtisac'), 'LNBB': ('"Loterie Nationale du Bénin" OR "LNB" BRVM', r'loterie nationale|\blnb\b'),
 'NEIC': ('"NEI-CEDA" OR "NEI CEDA"', r'nei.?ceda'), 'NSBC': ('"NSIA Banque"', r'nsia'), 'NTLC': ('"Nestlé Côte d\'Ivoire"', r'nestl'),
 'ONTBF': ('"Onatel"', r'onatel'), 'ORAC': ('"Orange Côte d\'Ivoire"', r'orange'), 'ORGT': ('"Oragroup"', r'oragroup'),
 'PALC': ('"Palm CI" OR "Palm Côte d\'Ivoire"', r'\bpalm'), 'PRSC': ('"Tractafric"', r'tractafric'), 'SAFC': ('"SAFCA" BRVM', r'safca'),
 'SCRC': ('"Sucrivoire"', r'sucrivoire'), 'SDCC': ('"SODECI" OR "SODE CI"', r'sode'), 'SDSC': ('"Africa Global Logistics" Côte d\'Ivoire OR "AGL" BRVM', r'africa global logistics|\bagl\b'),
 'SEMC': ('"Eviosys Packaging" OR "SIEM" BRVM', r'eviosys|\bsiem\b'), 'SGBC': ('"Société Générale Côte d\'Ivoire"', r'soci[ée]t[ée] g[ée]n[ée]rale'),
 'SHEC': ('"Vivo Energy Côte d\'Ivoire"', r'vivo energy'), 'SIBC': ('"Société Ivoirienne de Banque" OR "SIB" BRVM', r'\bsib\b|soci[ée]t[ée] ivoirienne de banque'),
 'SICC': ('"SICOR" Côte d\'Ivoire', r'sicor'), 'SIVC': ('"Erium" Côte d\'Ivoire OR "Air Liquide Côte d\'Ivoire"', r'erium|air liquide'),
 'SLBC': ('"Solibra"', r'solibra'), 'SMBC': ('"SMB" BRVM OR "Société Multinationale de Bitumes"', r'\bsmb\b|bitumes'),
 'SNTS': ('"Sonatel"', r'sonatel'), 'SOGC': ('"SOGB" Côte d\'Ivoire', r'sogb'), 'SPHC': ('"SAPH" Côte d\'Ivoire', r'\bsaph\b'),
 'STAC': ('"SETAO" Côte d\'Ivoire', r'setao'), 'STBC': ('"SITAB" Côte d\'Ivoire', r'sitab'),
 'TTLC': ('"TotalEnergies Marketing Côte d\'Ivoire"', r'totalenergies'), 'TTLS': ('"TotalEnergies Marketing Sénégal"', r'totalenergies'),
 'UNLC': ('"Unilever Côte d\'Ivoire"', r'unilever'), 'UNXC': ('"Uniwax"', r'uniwax'),
}

def gnews(q, must=None, n=8):
    u = 'https://news.google.com/rss/search?' + urllib.parse.urlencode({'q': q + ' when:120d', 'hl': 'fr', 'gl': 'CI', 'ceid': 'CI:fr'})
    root = ET.fromstring(get(u))
    out = []
    for it in root.iter('item'):
        ti = (it.findtext('title') or '').strip()
        src = (it.findtext('source') or '').strip()
        if src and ti.endswith(' - ' + src): ti = ti[:-len(src) - 3].strip()
        if must and not re.search(must, ti, re.I): continue
        if re.search(r'[—–-]\s*BRVM\s*$|^Tous les articles|\(\s*[A-Z]{3,6}\s*\)\s*[—–-]', ti): continue  # fiches valeur, pages de tags
        try:
            dt = email.utils.parsedate_to_datetime(it.findtext('pubDate')).astimezone(timezone.utc)
        except Exception:
            continue
        out.append([dt.strftime('%Y-%m-%dT%H:%MZ'), ti, it.findtext('link') or '', src])
    out.sort(key=lambda x: x[0], reverse=True)
    seen, res = set(), []
    for x in out:
        k = re.sub(r'\W+', '', x[1].lower())[:60]
        if k in seen: continue
        seen.add(k); res.append(x)
    return res[:n]

def news(old):
    full = NOW.minute < 10 or not old.get('s')  # titres : chaque heure ; marché : à chaque passage
    out = {'t': NOW.strftime('%Y-%m-%dT%H:%M:%SZ'), 'm': old.get('m', []), 's': old.get('s', {})}
    try:
        out['m'] = gnews('BRVM bourse', r'brvm|bourse|uemoa|march[ée] financier', 12)
        P('Actus marché :', len(out['m']))
    except Exception as ex:
        P('Actus marché : échec', repr(ex)[:120])
    if full:
        ok = 0
        for t, (q, must) in Q.items():
            try:
                r = gnews(q, must)
                if r: out['s'][t] = r; ok += 1
            except Exception as ex:
                P(' ', t, 'échec', repr(ex)[:80])
            time.sleep(0.6)
        P('Actus par titre :', ok, 'titres')
    return out

# ---------------- intraday ----------------
def intraday(L, path, keep=5):
    """Ajoute le relevé courant à l'historique intraday : {t, d:[séances], q:{TICKER:[[horodatage, cours, volume cumulé], ...]}}."""
    I = json.load(open(path)) if os.path.exists(path) else {'d': [], 'q': {}}
    d, hm = L['d'], L['h']
    if datetime.fromisoformat(d).weekday() > 4: return False
    ts = int(datetime.fromisoformat(f'{d}T{hm}:00+00:00').timestamp())
    if d not in I['d']: I['d'] = sorted(set(I['d'] + [d]))[-keep:]
    lo = int(datetime.fromisoformat(I['d'][0] + 'T00:00:00+00:00').timestamp())
    add = 0
    for t, row in L['q'].items():
        c, vol = row[0], row[2]
        A = [x for x in I['q'].get(t, []) if x[0] >= lo]
        if A and A[-1][0] >= ts: I['q'][t] = A; continue
        same = A and datetime.fromtimestamp(A[-1][0], timezone.utc).date().isoformat() == d
        # séance fermée : on n'ajoute que si le cours de clôture diffère du dernier relevé
        if L.get('st') != 'ouverte' and same and A[-1][1] == c: I['q'][t] = A; continue
        if L.get('st') != 'ouverte' and not same and not (6 <= int(hm[:2]) <= 18): I['q'][t] = A; continue
        A.append([ts, c, vol]); I['q'][t] = A; add += 1
    I['t'] = NOW.strftime('%Y-%m-%dT%H:%M:%SZ')
    json.dump(I, open(path, 'w'), separators=(',', ':'))
    P('Intraday :', add, 'relevés ajoutés à', hm, '·', len(I['d']), 'séances gardées')
    return True

def main():
    lp, np_ = os.path.join(ROOT, 'live.json'), os.path.join(ROOT, 'news.json')
    only = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if only in ('all', 'quotes'):
        try:
            L = quotes(); json.dump(L, open(lp, 'w'), ensure_ascii=False, separators=(',', ':'))
            P('Cours :', L['d'], L['h'], 'séance', L['st'] or '?', len(L['q']), 'lignes')
            intraday(L, os.path.join(ROOT, 'intraday.json'))
        except Exception as ex:
            P('Cours : échec', repr(ex)[:150])
    if only in ('all', 'news'):
        old = json.load(open(np_)) if os.path.exists(np_) else {}
        json.dump(news(old), open(np_, 'w'), ensure_ascii=False, separators=(',', ':'))
    dp = os.path.join(ROOT, 'docs.json')
    if only in ('all', 'docs') and (not os.path.exists(dp) or time.time() - os.path.getmtime(dp) > 6 * 3600 or only == 'docs'):
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import docs
            docs.OUT = dp; docs.main()
        except Exception as ex:
            P('Publications : échec', repr(ex)[:150])

main()
