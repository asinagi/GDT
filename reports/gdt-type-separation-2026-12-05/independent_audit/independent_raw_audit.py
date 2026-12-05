# -*- coding: utf-8 -*-
"""Independent raw -> graph audit for data/rdf/gdt.ttl.

Written from scratch. It reads only: the final graph, the raw source files and
(for dataset-level labels) data/metadata/datasets.csv. It does not import or
read the generator, the clean/contract files or any existing verifier.

Run from the repository root:
    py -3.12 -X utf8 reports/gdt-type-separation-2026-12-05/independent_audit/independent_raw_audit.py

Outputs (next to this script): results.json, mismatches.csv

Comparison tiers (per value)
  equal            graph lexical value == raw string, or (typed literal) the
                   same value under the datatype with no change of content
  equal_after_norm equal only after ONE named normalisation (listed below)
  mismatched       neither
  not_checkable    no raw value to compare against / rule not derivable

Named normalisations (nothing else is applied)
  ws            NFC + strip + collapse runs of whitespace to one space
  addr_join     TourAPI/Accessibility address = addr1 + ' ' + addr2
  addr_join+ws  addr_join, then ws
  round6_float  graph == round(float(raw), 6), i.e. binary floating-point
                rounding to 6 decimals. Where raw has exactly 7 decimals ending
                in 5 this is NOT always arithmetic half-up; those values are
                counted separately in results.json -> rounding_notes
  date8_to_iso  'YYYYMMDD' -> 'YYYY-MM-DD'
  ts14_to_iso   'YYYYMMDDhhmmss' -> 'YYYY-MM-DDThh:mm:ss'
  yn_to_bool    'Y'/'N' -> true/false
  fee_to_bool   '무료' -> true, '유료' -> false
  int_parse     decimal digit string -> integer
  code_map      raw code -> category concept via the table in CATEGORY_MAP
"""
import csv
import glob
import json
import math
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict, OrderedDict
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN, InvalidOperation

import rdflib
from rdflib import URIRef, Literal

HERE = os.path.dirname(os.path.abspath(__file__))
B = 'https://knowledgemap.kr/kogdt/'
K = B + 'def/'
S = 'https://schema.org/'
DCT = 'http://purl.org/dc/terms/'
PROV = 'http://www.w3.org/ns/prov#'
RDF_TYPE = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type'
SKOS = 'http://www.w3.org/2004/02/skos/core#'

GRAPH = 'data/rdf/gdt.ttl'
RAW = {
    'tourapi_pages': 'data/raw/tourapi/tourapi_all_page_*.json',
    'tourapi_all': 'data/raw/tourapi/tourapi_all.json',
    'tourapi_gunsan_all': 'data/raw/tourapi/tourapi_gunsan_all.json',
    'pet': 'data/raw/tourapi/pet/pet_tour_gunsan_raw.json',
    'acc_pages': 'data/raw/accessibility/pages/list_page_*.json',
    'acc_details': 'data/raw/accessibility/details',
    'foodservice': 'data/raw/foodservice/foodservice_gunsan_raw.csv',
    'parking': 'data/normalized/parking_gunsan_normalized.csv',
    'barrierfree': 'data/disabled_restaurant_gunsan.csv',
    'barrierfree_json': 'data/disabled_restaurant.json',
    'festivals': 'data/festivals/gunsan_festivals.csv',
    'beopjeongdong': 'data/raw/beopjeongdong/*.csv',
    'datasets': 'data/metadata/datasets.csv',
}

# raw code -> kogdt category local name. Source of the table: workbook sheet
# '클래스 매핑' (column '원천 분류') and '보조원천 매핑' row for faclTyCd.
CATEGORY_MAP = {
    'tourapi': {'12': 'tourist_attraction', '14': 'cultural_facility', '15': 'event',
                '25': 'travel_course', '28': 'leisure_sports', '32': 'accommodation',
                '38': 'shopping', '39': 'food'},
    'foodservice': {'일반음식점': 'food', '휴게음식점': 'cafe_or_snack', '제과점영업': 'bakery'},
    'parking': {'노외': 'parking_off_street', '노상': 'parking_on_street'},
    'barrierfree': {'일반음식점': 'food', '휴게음식점·제과점': 'rest_or_bakery',
                    '휴게음식점·제과점 등': 'rest_or_bakery'},
}
ACC_FIELDS = ['parking', 'publictransport', 'route', 'ticketoffice', 'promotion', 'wheelchair',
              'exit', 'elevator', 'restroom', 'auditorium', 'room', 'handicapetc', 'braileblock',
              'helpdog', 'guidehuman', 'audioguide', 'bigprint', 'brailepromotion', 'guidesystem',
              'blindhandicapetc', 'signguide', 'videoguide', 'hearingroom', 'hearinghandicapetc',
              'stroller', 'lactationroom', 'babysparechair', 'infantsfamilyetc']

# ---------------------------------------------------------------- helpers


def ws(s):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFC', s or '')).strip()


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def cload(p):
    with open(p, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


class Audit:
    def __init__(self):
        self.res = OrderedDict()
        self.mm = []
        self.norm_counts = Counter()
        self.tie_examples = []

    def _slot(self, source, field):
        return self.res.setdefault(source, OrderedDict()).setdefault(field, OrderedDict(
            compared=0, equal=0, equal_after_norm=0, mismatched=0, not_checkable=0,
            normalisations=OrderedDict()))

    def rec(self, source, field, id_, status, raw=None, graph=None, norm=None, note=''):
        s = self._slot(source, field)
        if status == 'nc':
            s['not_checkable'] += 1
            return
        s['compared'] += 1
        if status == 'eq':
            s['equal'] += 1
        elif status == 'norm':
            s['equal_after_norm'] += 1
            s['normalisations'][norm] = s['normalisations'].get(norm, 0) + 1
        else:
            s['mismatched'] += 1
            self.mm.append((source, id_, field, '' if raw is None else str(raw),
                            '' if graph is None else str(graph), note))

    def text(self, source, field, id_, raw, graph, pre=None):
        """raw/graph strings. pre = optional (name, value) already-normalised raw form."""
        if graph is None and (raw is None or raw == ''):
            self.rec(source, field, id_, 'nc')
            return
        if graph is None:
            self.rec(source, field, id_, 'mm', raw, None, note='raw has value, graph has none')
            return
        if raw is None or raw == '':
            self.rec(source, field, id_, 'mm', raw, graph, note='graph has value, raw is empty')
            return
        if pre is None:
            if graph == raw:
                self.rec(source, field, id_, 'eq')
            elif graph == ws(raw):
                self.rec(source, field, id_, 'norm', norm='ws')
            else:
                self.rec(source, field, id_, 'mm', raw, graph)
        else:
            name, val = pre
            if graph == val:
                self.rec(source, field, id_, 'norm', norm=name)
            elif graph == ws(val):
                self.rec(source, field, id_, 'norm', norm=name + '+ws')
            else:
                self.rec(source, field, id_, 'mm', raw, graph, note='after ' + name + ': ' + val)

    def coord(self, source, field, id_, raw, graph):
        if (raw is None or raw.strip() == '') and graph is None:
            self.rec(source, field, id_, 'nc')
            return
        if graph is None:
            self.rec(source, field, id_, 'mm', raw, None, note='raw has coordinate, graph has none')
            return
        if raw is None or raw.strip() == '':
            self.rec(source, field, id_, 'mm', raw, graph, note='graph has coordinate, raw is empty')
            return
        try:
            r = Decimal(raw.strip())
            g = Decimal(graph)
        except InvalidOperation:
            self.rec(source, field, id_, 'mm', raw, graph, note='not a number')
            return
        if r == g:
            self.rec(source, field, id_, 'eq')
        elif Decimal(repr(round(float(raw), 6))) == g:
            self.rec(source, field, id_, 'norm', norm='round6_float')
            hu = r.quantize(Decimal('0.000001'), ROUND_HALF_UP)
            scaled = r * Decimal(10) ** 7
            if scaled == scaled.to_integral_value() and int(scaled) % 10 == 5:
                self.norm_counts[source + ': exact ties (raw has 7 decimals ending in 5)'] += 1
                if hu == g:
                    self.norm_counts[source + ': ties rounded up (= arithmetic half-up)'] += 1
                else:
                    self.norm_counts[source + ': ties rounded DOWN (graph is 5e-7 deg below half-up)'] += 1
                    self.tie_examples.append((source, id_, field, raw, graph))
            elif hu != g:
                self.norm_counts[source + ': non-tie value that differs from half-up'] += 1
        else:
            self.rec(source, field, id_, 'mm', raw, graph)


def ts14(s):
    if s and re.fullmatch(r'\d{14}', s):
        return '%s-%s-%sT%s:%s:%s' % (s[:4], s[4:6], s[6:8], s[8:10], s[10:12], s[12:14])
    return None


def date8(s):
    if s and re.fullmatch(r'\d{8}', s):
        return '%s-%s-%s' % (s[:4], s[4:6], s[6:8])
    return None


def haversine(lat1, lon1, lat2, lon2, R=6371008.8):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


# ---------------------------------------------------------------- graph


class G:
    def __init__(self, path):
        g = rdflib.Graph()
        g.parse(path, format='turtle')
        self.n = len(g)
        self.spo = defaultdict(lambda: defaultdict(list))
        self.pred_count = Counter()
        self.iri_objects = set()
        for s, p, o in g:
            self.spo[str(s)][str(p)].append(o)
            self.pred_count[str(p)] += 1
            if isinstance(o, URIRef):
                self.iri_objects.add(str(o))
        self.subjects = sorted(self.spo)

    def one(self, s, p):
        v = self.spo.get(s, {}).get(p, [])
        if not v:
            return None
        if len(v) > 1:
            return sorted(str(x) for x in v)[0]
        return str(v[0])

    def all(self, s, p):
        return sorted(str(x) for x in self.spo.get(s, {}).get(p, []))

    def ids(self, prefix):
        """ids of nodes exactly one segment below prefix"""
        out = []
        for s in self.subjects:
            if s.startswith(prefix):
                rest = s[len(prefix):]
                if rest and '/' not in rest:
                    out.append(rest)
        return out

    def triples(self, s):
        out = []
        for p in sorted(self.spo.get(s, {})):
            for o in sorted(self.spo[s][p], key=str):
                if isinstance(o, Literal):
                    out.append((p, str(o), 'literal' + ('@' + o.language if o.language else '')
                                + ('^^' + str(o.datatype).split('#')[-1] if o.datatype else '')))
                else:
                    out.append((p, str(o), 'iri'))
        return out


def local(iri):
    return None if iri is None else iri.rstrip('/').rsplit('/', 1)[-1]


# ---------------------------------------------------------------- admin areas


class Beop:
    def __init__(self):
        path = sorted(glob.glob(RAW['beopjeongdong']))[0]
        self.rows = {}
        for r in cload(path):
            self.rows[r['법정동코드']] = r
        self.gunsan = {c: r for c, r in self.rows.items() if r['시군구명'] == '군산시'}
        self.sgg_code = [c for c, r in self.gunsan.items() if not r['읍면동명'] and not r['리명']]
        self.emd = defaultdict(list)   # name -> codes
        self.ri = defaultdict(list)    # name -> codes
        for c, r in self.gunsan.items():
            if r['리명']:
                self.ri[r['리명']].append(c)
            elif r['읍면동명']:
                self.emd[r['읍면동명']].append(c)

    def name(self, code):
        r = self.rows[code]
        return ' '.join(x for x in (r['시도명'], r['시군구명'], r['읍면동명'], r['리명']) if x)

    def parent(self, code):
        if code[2:] == '00000000':
            return None
        if code[5:] == '00000':
            return code[:2] + '00000000'
        if code[8:] == '00':
            return code[:5] + '00000'
        return code[:8] + '00'

    def level(self, code):
        if code[2:] == '00000000':
            return 'sido'
        if code[5:] == '00000':
            return 'sigungu'
        if code[8:] == '00':
            return 'eupmyeondong'
        return 'ri'

    def derive(self, addr):
        """My own, deliberately simple rule: split the raw address into tokens on
        whitespace, parentheses and commas; a token equal to a Gunsan 읍면동 name or
        리 name is evidence. Returns (set of candidate codes at the most specific
        level found, description)."""
        if not addr or '군산시' not in addr:
            return None, 'no 군산시 in address'
        toks = [t for t in re.split(r'[\s(),]+', addr) if t]
        # a token like '내흥동1044-1' (dong name glued to a lot number) counts as the dong name
        toks += [m.group(1) for t in toks for m in [re.fullmatch(r'(.*[동리가읍면])[\d-]+', t)] if m]
        emd = set()
        for t in toks:
            for c in self.emd.get(t, []):
                emd.add(c)
        ri = set()
        for t in toks:
            for c in self.ri.get(t, []):
                if not emd or c[:8] + '00' in emd:
                    ri.add(c)
        if ri:
            return ri, 'ri token'
        if emd:
            return emd, 'emd token'
        return set(self.sgg_code), 'sigungu only'


# ---------------------------------------------------------------- main


def main():
    if not os.path.exists(GRAPH):
        sys.exit('run from the repository root')
    A = Audit()
    info = OrderedDict()
    g = G(GRAPH)
    info['graph'] = {'file': GRAPH, 'triples': g.n}
    beop = Beop()

    place_ids = {s: g.ids(B + 'place/' + s + '/') for s in ('tourapi', 'foodservice', 'parking', 'barrierfree')}
    src_ids = {s: g.ids(B + 'source/' + s + '/') for s in
               ('tourapi', 'foodservice', 'parking', 'barrierfree', 'accessibility', 'pettour')}
    info['graph_node_counts'] = {'place': {k: len(v) for k, v in place_ids.items()},
                                 'source': {k: len(v) for k, v in src_ids.items()}}

    def P(src, i):
        return B + 'place/' + src + '/' + i

    def SR(src, i):
        return B + 'source/' + src + '/' + i

    def common_source(src, i, raw_name, natural=None):
        s = SR(src, i)
        A.text(src, 'source.sourceId', i, i, g.one(s, K + 'sourceId'))
        gi = g.one(s, DCT + 'identifier')
        A.rec(src, 'source.dcterms:identifier(prefix:id)', i, 'eq' if gi == src + ':' + i else 'mm',
              src + ':' + i, gi)
        if natural is not None:
            A.text(src, 'source.sourceNaturalId', i, natural, g.one(s, K + 'sourceNaturalId'))
        if raw_name is not None:
            A.text(src, 'source.name', i, raw_name, g.one(s, S + 'name'))

    def place_basic(src, i):
        p = P(src, i)
        gi = g.one(p, DCT + 'identifier')
        A.rec(src, 'place.dcterms:identifier(P-src-id)', i, 'eq' if gi == 'P-%s-%s' % (src, i) else 'mm',
              'P-%s-%s' % (src, i), gi)
        links = set(g.all(p, K + 'hasSourceRecord')) | set(g.all(p, K + 'anchorSourceRecord')) | set(
            g.all(p, PROV + 'wasDerivedFrom'))
        missing = [x for x in links if x not in g.spo]
        A.rec(src, 'place.links_to_existing_source_nodes', i, 'eq' if not missing else 'mm', '', ';'.join(missing))

    def category(src, i, raw_code):
        gc = local(g.one(P(src, i), K + 'category'))
        exp = CATEGORY_MAP[src].get(raw_code)
        if exp is None:
            A.rec(src, 'place.category', i, 'mm', raw_code, gc, note='raw code not in mapping table')
        elif gc == exp:
            A.rec(src, 'place.category', i, 'norm', norm='code_map')
        else:
            A.rec(src, 'place.category', i, 'mm', raw_code, gc, note='expected ' + exp)

    def admin(src, i, raw_addr, extra_prefix=None):
        ga = local(g.one(P(src, i), K + 'inAdminArea'))
        if ga is None:
            A.rec(src, 'place.inAdminArea', i, 'mm', raw_addr + (' | lDong=' + extra_prefix if extra_prefix else ''), None,
                  note='no admin area in graph')
            return
        if ga not in beop.rows:
            A.rec(src, 'place.inAdminArea', i, 'mm', raw_addr, ga, note='code not in raw legal-dong table')
            return
        if extra_prefix and not ga.startswith(extra_prefix):
            A.rec(src, 'place.inAdminArea', i, 'mm', raw_addr + ' | lDong=' + extra_prefix, ga,
                  note='code prefix differs from raw lDongRegnCd+lDongSignguCd')
            return
        cand, how = beop.derive(raw_addr)
        if cand is None:
            A.rec(src, 'place.inAdminArea', i, 'mm', raw_addr, ga + ' ' + beop.name(ga), note=how)
        elif ga in cand:
            A.rec(src, 'place.inAdminArea', i, 'norm', norm='own token rule: ' + how
                  + (' (unique)' if len(cand) == 1 else ' (one of several same-named)'))
        else:
            A.rec(src, 'place.inAdminArea', i, 'mm', raw_addr, ga + ' ' + beop.name(ga),
                  note='own token rule gives ' + ','.join(sorted(cand)) + ' via ' + how)

    # ============================================================ TourAPI
    tour = {}
    for p in sorted(glob.glob(RAW['tourapi_pages'])):
        for it in jload(p)['response']['body']['items']['item']:
            tour[it['contentid']] = it
    info['tourapi_raw'] = {'file': RAW['tourapi_pages'], 'records': len(tour)}
    # raw-internal consistency (pages vs merged file vs Gunsan pull)
    merged = {it['contentid']: it for it in jload(RAW['tourapi_all'])['items']}
    info['tourapi_raw']['merged_file_identical_to_pages'] = (merged == tour)
    gun = {it['contentid']: it for it in jload(RAW['tourapi_gunsan_all'])['items']}
    diff_fields = Counter()
    for cid, it in gun.items():
        if cid in tour:
            for k in it:
                if it[k] != tour[cid].get(k):
                    diff_fields[k] += 1
    info['tourapi_raw']['gunsan_pull_records'] = len(gun)
    info['tourapi_raw']['gunsan_pull_vs_national_field_differences'] = dict(diff_fields)

    def tour_addr(it):
        a1, a2 = it.get('addr1') or '', it.get('addr2') or ''
        return a1 if not a2 else a1 + ' ' + a2

    for i in place_ids['tourapi']:
        it = tour.get(i)
        if it is None:
            A.rec('tourapi', 'place.id_in_raw', i, 'mm', None, i, note='orphan')
            continue
        A.rec('tourapi', 'place.id_in_raw', i, 'eq')
        p = P('tourapi', i)
        place_basic('tourapi', i)
        A.text('tourapi', 'place.name', i, it['title'], g.one(p, S + 'name'))
        ad = g.one(p, S + 'address')
        ga = g.one(ad, S + 'name') if ad else None
        if it.get('addr2'):
            A.text('tourapi', 'place.address', i, it['addr1'] + ' | ' + it['addr2'], ga, pre=('addr_join', tour_addr(it)))
        else:
            A.text('tourapi', 'place.address', i, it['addr1'], ga)
        A.text('tourapi', 'place.postalCode', i, it.get('zipcode'), g.one(ad, S + 'postalCode') if ad else None)
        A.text('tourapi', 'place.telephone', i, it.get('tel'), g.one(p, S + 'telephone'))
        A.coord('tourapi', 'place.latitude', i, it.get('mapy'), g.one(p, S + 'latitude'))
        A.coord('tourapi', 'place.longitude', i, it.get('mapx'), g.one(p, S + 'longitude'))
        category('tourapi', i, it.get('contenttypeid'))
        admin('tourapi', i, tour_addr(it), (it.get('lDongRegnCd') or '') + (it.get('lDongSignguCd') or ''))
    for i in src_ids['tourapi']:
        it = tour.get(i)
        if it is None:
            A.rec('tourapi', 'source.id_in_raw', i, 'mm', None, i, note='orphan')
            continue
        A.rec('tourapi', 'source.id_in_raw', i, 'eq')
        common_source('tourapi', i, it['title'], natural=i)
        s = SR('tourapi', i)
        for f, pred in (('createdtime', 'created'), ('modifiedtime', 'modified')):
            gv = g.one(s, DCT + pred)
            exp = ts14(it.get(f))
            if exp is None:
                A.rec('tourapi', 'source.' + pred, i, 'mm' if gv else 'nc', it.get(f), gv, note='raw not 14 digits')
            elif gv == exp:
                A.rec('tourapi', 'source.' + pred, i, 'norm', norm='ts14_to_iso')
            else:
                A.rec('tourapi', 'source.' + pred, i, 'mm', it.get(f), gv)
    # raw rows with any Gunsan evidence that are not in the graph
    gset = set(place_ids['tourapi'])
    ev = []
    for cid, it in tour.items():
        e = []
        if '군산' in (it.get('addr1') or '') + (it.get('addr2') or ''):
            e.append('addr')
        if it.get('lDongRegnCd') == '52' and it.get('lDongSignguCd') == '130':
            e.append('lDong 52/130')
        if it.get('areacode') == '37' and it.get('sigungucode') == '2':
            e.append('areacode 37/2')
        if e and cid not in gset:
            ev.append({'contentid': cid, 'title': it['title'], 'addr1': it.get('addr1'),
                       'areacode': it.get('areacode'), 'sigungucode': it.get('sigungucode'),
                       'lDongRegnCd': it.get('lDongRegnCd'), 'lDongSignguCd': it.get('lDongSignguCd'),
                       'gunsan_evidence': e})
    info['tourapi_raw']['raw_total'] = len(tour)
    info['tourapi_raw']['in_graph'] = len(gset)
    info['tourapi_raw']['raw_with_some_gunsan_evidence_not_in_graph'] = sorted(ev, key=lambda x: x['contentid'])
    info['tourapi_raw']['graph_contenttypeid'] = dict(sorted(Counter(tour[i]['contenttypeid'] for i in gset if i in tour).items()))

    # ============================================================ Accessibility
    acc = {}
    for p in sorted(glob.glob(RAW['acc_pages'])):
        for it in jload(p)['response']['body']['items']['item']:
            acc[it['contentid']] = it
    info['accessibility_raw'] = {'list_file': RAW['acc_pages'], 'list_records': len(acc),
                                 'detail_dir': RAW['acc_details']}
    acc_reason_x = Counter()
    for i in src_ids['accessibility']:
        it = acc.get(i)
        if it is None:
            A.rec('accessibility', 'source.id_in_raw', i, 'mm', None, i, note='orphan')
            continue
        A.rec('accessibility', 'source.id_in_raw', i, 'eq')
        common_source('accessibility', i, it['title'], natural=i)
        s = SR('accessibility', i)
        for f, pred in (('createdtime', 'created'), ('modifiedtime', 'modified')):
            gv = g.one(s, DCT + pred)
            exp = ts14(it.get(f))
            if exp is not None and gv == exp:
                A.rec('accessibility', 'source.' + pred, i, 'norm', norm='ts14_to_iso')
            else:
                A.rec('accessibility', 'source.' + pred, i, 'mm', it.get(f), gv)
        # attached to the TourAPI place with the same contentid?
        hp = P('tourapi', i)
        ok = hp in g.spo and s in g.all(hp, K + 'hasSourceRecord')
        A.rec('accessibility', 'attached_to_place/tourapi/{same id}', i, 'eq' if ok else 'mm', i, hp if hp in g.spo else None)
        # same record in both raw lists: do title/coords agree? (raw-vs-raw, informational)
        dpath = os.path.join(RAW['acc_details'], i + '.json')
        det = jload(dpath) if os.path.exists(dpath) else None
        for f in ACC_FIELDS:
            c = hp + '/condition/ACCESSIBILITY.' + f
            gr = local(g.one(c, K + 'reasonCode'))
            gs_ = local(g.one(c, K + 'conditionStatus'))
            if det is None:
                exp = 'ACC_DETAIL_NOT_COLLECTED'
                rawv = '(no detail file)'
            else:
                rawv = det.get(f)
                exp = 'ACC_TEXT_PRESENT' if (rawv or '').strip() else 'ACC_FIELD_EMPTY_AFTER_FETCH'
            acc_reason_x[(exp, gr, gs_)] += 1
            dsrc = g.all(c, PROV + 'wasDerivedFrom')
            if gr == exp and dsrc == [s]:
                A.rec('accessibility', 'condition.reasonCode(28 fields)', i + ':' + f, 'norm',
                      norm='text present / empty / no detail file -> reason code')
            else:
                A.rec('accessibility', 'condition.reasonCode(28 fields)', i + ':' + f, 'mm', rawv,
                      str(gr) + ' from ' + ';'.join(dsrc), note='expected ' + exp)
    info['accessibility_raw']['condition_crosstab(expected_reason,graph_reason,graph_status)'] = {
        ' | '.join(str(x) for x in k): v for k, v in sorted(acc_reason_x.items(), key=str)}
    accg = set(src_ids['accessibility'])
    ev = []
    for cid, it in acc.items():
        e = []
        if '군산' in (it.get('addr1') or '') + (it.get('addr2') or ''):
            e.append('addr')
        if it.get('lDongRegnCd') == '52' and it.get('lDongSignguCd') == '130':
            e.append('lDong 52/130')
        if it.get('areacode') == '37' and it.get('sigungucode') == '2':
            e.append('areacode 37/2')
        if e and cid not in accg:
            ev.append({'contentid': cid, 'title': it['title'], 'addr1': it.get('addr1'), 'gunsan_evidence': e})
    info['accessibility_raw']['in_graph'] = len(accg)
    info['accessibility_raw']['raw_with_some_gunsan_evidence_not_in_graph'] = ev
    info['accessibility_raw']['graph_records_with_detail_file'] = sum(
        os.path.exists(os.path.join(RAW['acc_details'], i + '.json')) for i in accg)
    # TourAPI places that carry ACCESSIBILITY conditions without an accessibility source record
    stray = 0
    for i in place_ids['tourapi']:
        has = any('/condition/ACCESSIBILITY.' in c for c in g.all(P('tourapi', i), K + 'hasCondition'))
        if has and i not in accg:
            stray += 1
    info['accessibility_raw']['tourapi_places_with_accessibility_conditions_but_no_accessibility_record'] = stray

    # ============================================================ Pet tour
    pet = {it['contentid']: it for it in jload(RAW['pet'])['items']}
    info['pettour_raw'] = {'file': RAW['pet'], 'records': len(pet),
                           'status': dict(Counter(it['status'] for it in pet.values()))}
    for i in src_ids['pettour']:
        it = pet.get(i)
        if it is None:
            A.rec('pettour', 'source.id_in_raw', i, 'mm', None, i, note='orphan')
            continue
        A.rec('pettour', 'source.id_in_raw', i, 'eq')
        s = SR('pettour', i)
        # the pet raw file has no title; the only raw title for this contentid is TourAPI's
        common_source('pettour', i, None, natural=i)
        gname = g.one(s, S + 'name')
        tt = tour.get(i, {}).get('title')
        if tt is None:
            A.rec('pettour', 'source.name(raw pet file has no name; compared with TourAPI title)', i, 'mm', None, gname)
        else:
            A.text('pettour', 'source.name(raw pet file has no name; compared with TourAPI title)', i, tt, gname)
        raw = it.get('raw') or {}
        parts = [raw.get(k) or '' for k in ('acmpyPsblCpam', 'acmpyNeedMtr', 'etcAcmpyInfo')]
        exp_desc = '\n'.join(x for x in parts if x)
        gd = g.one(s, S + 'description')
        if not exp_desc and gd is None:
            A.rec('pettour', 'source.description', i, 'nc')
        elif gd == exp_desc:
            A.rec('pettour', 'source.description', i, 'norm',
                  norm="join acmpyPsblCpam, acmpyNeedMtr, etcAcmpyInfo with '\\n' (non-empty only)")
        else:
            A.rec('pettour', 'source.description', i, 'mm', exp_desc, gd)
        c = P('tourapi', i) + '/condition/PET_ACCOMPANY'
        gr, gs_, gq = (local(g.one(c, K + x)) for x in ('reasonCode', 'conditionStatus', 'qualifier'))
        if it['status'] == 'NO_DATA':
            exp = ('PET_NO_DATA', 'NO_INFORMATION', None)
        else:
            t = raw.get('acmpyTypeCd') or ''
            q = 'ALL_AREAS' if t.startswith('전구역') else ('PARTIAL_AREAS' if t.startswith('일부구역') else '?')
            exp = ('PET_EXPLICIT_ALLOWED', 'MET', q) if '동반가능' in t else ('?', '?', '?')
        if (gr, gs_, gq) == exp and g.all(c, PROV + 'wasDerivedFrom') == [s]:
            A.rec('pettour', 'condition.PET_ACCOMPANY(reason,status,qualifier)', i, 'norm',
                  norm='status NO_DATA -> PET_NO_DATA/NO_INFORMATION; acmpyTypeCd 전구역/일부구역 동반가능 -> MET + ALL/PARTIAL')
        else:
            A.rec('pettour', 'condition.PET_ACCOMPANY(reason,status,qualifier)', i, 'mm',
                  it['status'] + ' / ' + str(raw.get('acmpyTypeCd')), str((gr, gs_, gq)), note='expected ' + str(exp))
        # derived amenity feature
        f = P('tourapi', i) + '/feature/pet-accompany'
        if it['status'] == 'AVAILABLE':
            t = raw.get('acmpyTypeCd') or ''
            expn = '반려동물 동반 가능(%s)' % t.replace(' 동반가능', '')
            ok = g.one(f, S + 'name') == expn and g.one(f, S + 'value') == 'true'
            A.rec('pettour', 'feature.pet-accompany(name,value)', i, 'norm' if ok else 'mm', t,
                  str(g.one(f, S + 'name')) + ' / ' + str(g.one(f, S + 'value')),
                  norm="acmpyTypeCd 'X 동반가능' -> name '반려동물 동반 가능(X)', value true")
        elif f in g.spo:
            A.rec('pettour', 'feature.pet-accompany(name,value)', i, 'mm', it['status'], 'feature node exists')
    info['pettour_raw']['in_graph'] = len(src_ids['pettour'])
    info['pettour_raw']['raw_not_in_graph'] = [
        {'contentid': c, 'status': pet[c]['status'], 'tourapi_title': tour.get(c, {}).get('title'),
         'tourapi_addr1': tour.get(c, {}).get('addr1'), 'tourapi_place_in_graph': c in gset}
        for c in sorted(set(pet) - set(src_ids['pettour']))]
    info['pettour_raw']['tourapi_places_without_any_PET_condition'] = sum(
        1 for i in place_ids['tourapi'] if (P('tourapi', i) + '/condition/PET_ACCOMPANY') not in g.spo)

    # ============================================================ Foodservice
    food_rows = cload(RAW['foodservice'])
    food = {r['BSN_LCNS_LEDG_NO']: r for r in food_rows}
    info['foodservice_raw'] = {'file': RAW['foodservice'], 'rows': len(food_rows), 'unique_keys': len(food)}
    sgg = beop.sgg_code[0] if beop.sgg_code else None
    for i in place_ids['foodservice']:
        r = food.get(i)
        if r is None:
            A.rec('foodservice', 'place.id_in_raw', i, 'mm', None, i, note='orphan')
            continue
        A.rec('foodservice', 'place.id_in_raw', i, 'eq')
        p = P('foodservice', i)
        place_basic('foodservice', i)
        A.text('foodservice', 'place.name', i, r['BSSH_NM'], g.one(p, S + 'name'))
        ad = g.one(p, S + 'address')
        A.text('foodservice', 'place.address', i, r['LOCP_ADDR'], g.one(ad, S + 'name') if ad else None)
        A.coord('foodservice', 'place.latitude', i, r['SITE_Y'], g.one(p, S + 'latitude'))
        A.coord('foodservice', 'place.longitude', i, r['SITE_X'], g.one(p, S + 'longitude'))
        category('foodservice', i, r['INDUTY_NM'])
        admin('foodservice', i, r['LOCP_ADDR'])
        # stated as ACTIVE: raw closure date must be empty
        st = local(g.one(p, K + 'placeStatus'))
        A.rec('foodservice', 'place.placeStatus ACTIVE vs CLSBIZ_DT empty', i,
              'norm' if (st == 'ACTIVE' and not r['CLSBIZ_DT'].strip()) else 'mm', r['CLSBIZ_DT'], st,
              norm='empty CLSBIZ_DT -> ACTIVE')
        c = p + '/condition/PET_ACCOMPANY'
        gr, gs_ = local(g.one(c, K + 'reasonCode')), local(g.one(c, K + 'conditionStatus'))
        exp = ('PET_FIELD_EMPTY', 'NO_INFORMATION') if not r['PET_OUTIN_YN'].strip() else (
            'PET_SOURCE_MEANING_UNVERIFIED', 'INDETERMINATE')
        A.rec('foodservice', 'condition.PET_ACCOMPANY(reason,status)', i, 'norm' if (gr, gs_) == exp else 'mm',
              r['PET_OUTIN_YN'], str((gr, gs_)), norm='empty -> PET_FIELD_EMPTY/NO_INFORMATION; Y or N -> PET_SOURCE_MEANING_UNVERIFIED/INDETERMINATE',
              note='expected ' + str(exp))
    for i in src_ids['foodservice']:
        r = food.get(i)
        if r is None:
            A.rec('foodservice', 'source.id_in_raw', i, 'mm', None, i, note='orphan')
            continue
        A.rec('foodservice', 'source.id_in_raw', i, 'eq')
        common_source('foodservice', i, r['BSSH_NM'], natural=i)
        s = SR('foodservice', i)
        idn = g.one(s, S + 'identifier')
        A.text('foodservice', 'source.licenceNumber(LCNS_NO)', i, r['LCNS_NO'], g.one(idn, S + 'value') if idn else None)
        gv = g.one(s, K + 'licenseDate')
        exp = date8(r['PRMS_DT'])
        if exp is None:
            A.rec('foodservice', 'source.licenseDate(PRMS_DT)', i, 'mm' if gv else 'nc', r['PRMS_DT'], gv)
        else:
            valid = True
            try:
                import datetime
                datetime.date(int(exp[:4]), int(exp[5:7]), int(exp[8:10]))
            except ValueError:
                valid = False
            if gv == exp and valid:
                A.rec('foodservice', 'source.licenseDate(PRMS_DT)', i, 'norm', norm='date8_to_iso')
            else:
                A.rec('foodservice', 'source.licenseDate(PRMS_DT)', i, 'mm', r['PRMS_DT'], gv,
                      note='' if valid else 'not a calendar date')
    fg = set(place_ids['foodservice'])
    tab = Counter()
    for k, r in food.items():
        tab[('in_graph' if k in fg else 'not_in_graph',
             'closure_date_present' if r['CLSBIZ_DT'].strip() else 'closure_date_empty',
             r['INDUTY_NM'],
             'addr_gunsan' if '군산시' in r['LOCP_ADDR'] else 'addr_other:' + r['LOCP_ADDR'])] += 1
    info['foodservice_raw']['in_graph'] = len(fg)
    info['foodservice_raw']['not_in_graph'] = len(food) - len(fg & set(food))
    info['foodservice_raw']['tabulation(in_graph,closure,business_type,address)'] = [
        {'in_graph': a, 'closure': b, 'business_type': c, 'address': d, 'rows': n}
        for (a, b, c, d), n in sorted(tab.items())]
    info['foodservice_raw']['graph_places_without_coordinates'] = [
        {'id': i, 'SITE_X': food[i]['SITE_X'], 'SITE_Y': food[i]['SITE_Y']}
        for i in place_ids['foodservice'] if i in food and g.one(P('foodservice', i), S + 'latitude') is None]
    info['foodservice_raw']['raw_columns_never_in_graph_but_non_empty'] = {
        c: sum(1 for i in fg if i in food and food[i][c].strip())
        for c in ('TELNO', 'PRSDNT_NM', 'HG_LV', 'CRET_DTM', 'LAST_UPDT_DTM', 'INSTT_NM')}

    # ============================================================ Parking
    park_rows = cload(RAW['parking'])
    park = {r['parking_id']: r for r in park_rows}
    info['parking_raw'] = {
        'file_treated_as_source': RAW['parking'],
        'note': 'No raw parking file exists in the repository; this "normalized" CSV is the earliest file found.',
        'rows': len(park_rows), 'unique_parking_id': len(park)}
    for i in place_ids['parking']:
        r = park.get(i)
        if r is None:
            A.rec('parking', 'place.id_in_raw', i, 'mm', None, i, note='orphan')
            continue
        A.rec('parking', 'place.id_in_raw', i, 'eq')
        p = P('parking', i)
        place_basic('parking', i)
        A.text('parking', 'place.name', i, r['name'], g.one(p, S + 'name'))
        ad = g.one(p, S + 'address')
        A.text('parking', 'place.address', i, r['address'], g.one(ad, S + 'name') if ad else None)
        A.coord('parking', 'place.latitude', i, r['latitude'], g.one(p, S + 'latitude'))
        A.coord('parking', 'place.longitude', i, r['longitude'], g.one(p, S + 'longitude'))
        category('parking', i, r['주차장유형'])
        admin('parking', i, r['address'])
        cap = g.one(p, S + 'additionalProperty')
        gv = g.one(cap, S + 'value') if cap else None
        rv = r['주차구획수'].strip()
        if rv.isdigit() and gv is not None and int(rv) == int(gv):
            A.rec('parking', 'place.capacity(주차구획수)', i, 'eq' if rv == gv else 'norm', norm='int_parse')
        else:
            A.rec('parking', 'place.capacity(주차구획수)', i, 'mm', rv, gv)
        gv = g.one(p, S + 'isAccessibleForFree')
        exp = {'무료': 'true', '유료': 'false'}.get(r['요금정보'].strip())
        A.rec('parking', 'place.isAccessibleForFree(요금정보)', i, 'norm' if (exp and gv == exp) else 'mm',
              r['요금정보'], gv, norm='fee_to_bool')
        feat = g.one(p, S + 'amenityFeature')
        gv = g.one(feat, S + 'value') if feat else None
        rv = r['장애인전용주차구역보유여부'].strip()
        exp = {'Y': 'true', 'N': 'false'}.get(rv)
        if exp is None and gv is None:
            A.rec('parking', 'place.disabledParking(장애인전용주차구역보유여부)', i, 'nc')
        else:
            A.rec('parking', 'place.disabledParking(장애인전용주차구역보유여부)', i,
                  'norm' if (exp is not None and gv == exp) else 'mm', rv, gv, norm='yn_to_bool')
    for i in src_ids['parking']:
        r = park.get(i)
        if r is None:
            A.rec('parking', 'source.id_in_raw', i, 'mm', None, i, note='orphan')
            continue
        A.rec('parking', 'source.id_in_raw', i, 'eq')
        common_source('parking', i, r['name'], natural=r['source_id'])
    info['parking_raw']['in_graph'] = len(place_ids['parking'])
    info['parking_raw']['raw_not_in_graph'] = sorted(set(park) - set(place_ids['parking']))
    hours_cols = [c for c in park_rows[0] if '운영' in c]
    info['parking_raw']['operating_hours_distinct_value_sets'] = len({tuple(r[c] for c in hours_cols) for r in park_rows})
    info['parking_raw']['fee_amount_columns_non_empty_rows'] = {
        c: sum(1 for r in park_rows if r[c].strip() and r[c].strip() != '0')
        for c in ('주차기본요금', '추가단위요금', '1일주차권요금', '월정기권요금')}
    info['parking_raw']['paid_rows(요금정보=유료)'] = [r['parking_id'] + ' ' + r['name'] for r in park_rows if r['요금정보'] == '유료']
    dsm = g.one(B + 'dataset/PARKING-GUNSAN-20260417', DCT + 'modified')
    dates = sorted({r['데이터기준일자'] for r in park_rows})
    A.rec('parking', 'dataset.modified(데이터기준일자)', 'PARKING-GUNSAN-20260417',
          'eq' if dates == [dsm] else 'mm', ';'.join(dates), dsm)

    # ============================================================ Barrier-free restaurants
    bf_rows = cload(RAW['barrierfree'])
    bf = {r['faclInfId']: r for r in bf_rows}
    info['barrierfree_raw'] = {'file': RAW['barrierfree'], 'rows': len(bf_rows), 'unique_ids': len(bf)}
    if os.path.exists(RAW['barrierfree_json']):
        jj = jload(RAW['barrierfree_json'])
        same = len(jj) == len(bf_rows) and all(
            str(a['faclInfId']) == b['faclInfId'] and a['faclNm'] == b['faclNm'] and a['lcMnad'] == b['lcMnad']
            and Decimal(str(a['faclLat'])) == Decimal(b['faclLat']) and Decimal(str(a['faclLng'])) == Decimal(b['faclLng'])
            for a, b in zip(jj, bf_rows))
        info['barrierfree_raw']['csv_agrees_with_json_copy(id,name,address,lat,lng)'] = same
    for i in place_ids['barrierfree']:
        r = bf.get(i)
        if r is None:
            A.rec('barrierfree', 'place.id_in_raw', i, 'mm', None, i, note='orphan')
            continue
        A.rec('barrierfree', 'place.id_in_raw', i, 'eq')
        p = P('barrierfree', i)
        place_basic('barrierfree', i)
        A.text('barrierfree', 'place.name', i, r['faclNm'], g.one(p, S + 'name'))
        ad = g.one(p, S + 'address')
        A.text('barrierfree', 'place.address', i, r['lcMnad'], g.one(ad, S + 'name') if ad else None)
        A.coord('barrierfree', 'place.latitude', i, r['faclLat'], g.one(p, S + 'latitude'))
        A.coord('barrierfree', 'place.longitude', i, r['faclLng'], g.one(p, S + 'longitude'))
        category('barrierfree', i, r['faclTyCd'])
    for i in src_ids['barrierfree']:
        if i not in bf:
            A.rec('barrierfree', 'source.id_in_raw', i, 'mm', None, i, note='orphan')
            continue
        A.rec('barrierfree', 'source.id_in_raw', i, 'eq')
        common_source('barrierfree', i, None)
    bg = set(place_ids['barrierfree'])
    excl = [r for r in bf_rows if r['faclInfId'] not in bg]
    incl = [r for r in bf_rows if r['faclInfId'] in bg]

    def box(rows):
        la = [float(r['faclLat']) for r in rows if r['faclLat']]
        lo = [float(r['faclLng']) for r in rows if r['faclLng']]
        return {'lat_min': min(la), 'lat_max': max(la), 'lng_min': min(lo), 'lng_max': max(lo)} if la else {}
    info['barrierfree_raw']['in_graph'] = len(bg)
    info['barrierfree_raw']['not_in_graph'] = len(excl)
    info['barrierfree_raw']['tabulation(in_graph,faclTyCd,salStaNm)'] = [
        {'in_graph': a, 'faclTyCd': b, 'salStaNm': c, 'rows': n} for (a, b, c), n in sorted(Counter(
            ('in_graph' if r['faclInfId'] in bg else 'not_in_graph', r['faclTyCd'], r['salStaNm']) for r in bf_rows).items())]
    info['barrierfree_raw']['coordinate_box_in_graph'] = box(incl)
    info['barrierfree_raw']['coordinate_box_not_in_graph'] = box(excl)
    info['barrierfree_raw']['not_in_graph_names'] = sorted(r['faclNm'] for r in excl)
    # duplicates by (name,address) inside the raw file
    dup = Counter((r['faclNm'], r['lcMnad']) for r in bf_rows)
    info['barrierfree_raw']['raw_duplicate_name_address_groups'] = sum(1 for v in dup.values() if v > 1)
    info['barrierfree_raw']['in_graph_duplicate_name_address_groups'] = sum(
        1 for v in Counter((r['faclNm'], r['lcMnad']) for r in incl).values() if v > 1)

    # ============================================================ Admin areas (legal-dong table)
    admin_ids = g.ids(B + 'admin/')
    used = set()
    for src in place_ids:
        for i in place_ids[src]:
            a = local(g.one(P(src, i), K + 'inAdminArea'))
            if a:
                used.add(a)
    for c in admin_ids:
        a = B + 'admin/' + c
        r = beop.rows.get(c)
        if r is None:
            A.rec('beopjeongdong', 'admin.id_in_raw', c, 'mm', None, c, note='orphan')
            continue
        A.rec('beopjeongdong', 'admin.id_in_raw', c, 'eq')
        gn = g.one(a, S + 'name')
        A.rec('beopjeongdong', 'admin.name', c, 'norm' if gn == beop.name(c) else 'mm', beop.name(c), gn,
              norm="join 시도명, 시군구명, 읍면동명, 리명 with ' ' (non-empty only)")
        A.text('beopjeongdong', 'admin.created(생성일자)', c, r['생성일자'], g.one(a, DCT + 'created'))
        A.text('beopjeongdong', 'admin.dcterms:identifier', c, c, g.one(a, DCT + 'identifier'))
        par = beop.parent(c)
        gp = local(g.one(a, S + 'containedInPlace'))
        A.rec('beopjeongdong', 'admin.containedInPlace(derived from code digits)', c,
              'norm' if gp == par else 'mm', par, gp, norm='zero-fill lower digits of the code')
        gl = local(g.one(a, K + 'adminLevel'))
        A.rec('beopjeongdong', 'admin.adminLevel(derived from code digits)', c,
              'norm' if gl == beop.level(c) else 'mm', beop.level(c), gl, norm='level from code digits')
    info['beopjeongdong_raw'] = {
        'file': 'data/raw/beopjeongdong/ (single CSV)', 'rows': len(beop.rows), 'gunsan_rows': len(beop.gunsan),
        'admin_nodes_in_graph': len(admin_ids), 'admin_nodes_referenced_by_a_place': len(used),
        'admin_nodes_not_referenced_by_any_place': len(set(admin_ids) - used),
        'gunsan_raw_codes_without_graph_node': sorted(set(beop.gunsan) - set(admin_ids)),
        'graph_nodes_outside_gunsan_rows': sorted(set(admin_ids) - set(beop.gunsan))}

    # ============================================================ Spatial relations (recomputed from raw)
    def rc(v):
        # same rounding the graph's coordinates were observed to follow (see round6_float)
        return round(float(v.strip()), 6)
    pk_xy = {i: (rc(r['latitude']), rc(r['longitude'])) for i, r in park.items()
             if r['latitude'].strip() and r['longitude'].strip()}
    subj_xy = {}
    for i in place_ids['tourapi']:
        if i in tour and tour[i].get('mapy') and tour[i].get('mapx'):
            subj_xy[('tourapi', i)] = (rc(tour[i]['mapy']), rc(tour[i]['mapx']))
    for i in place_ids['foodservice']:
        if i in food and food[i]['SITE_Y'].strip() and food[i]['SITE_X'].strip():
            subj_xy[('foodservice', i)] = (rc(food[i]['SITE_Y']), rc(food[i]['SITE_X']))
    expected = {}
    near_boundary = 0
    for key, (la, lo) in subj_xy.items():
        ds = []
        for pid, (pla, plo) in pk_xy.items():
            if abs(pla - la) > 0.004:
                continue
            d = haversine(la, lo, pla, plo)
            if abs(d - 300) < 0.05:
                near_boundary += 1
            if d <= 300:
                ds.append((d, pid))
        ds.sort()
        expected[key] = ds[:3]
    rel_ids = g.ids(B + 'relation/')
    got = defaultdict(list)
    for rid in rel_ids:
        r = B + 'relation/' + rid
        sub = g.one(r, K + 'relationSubject')[len(B + 'place/'):].split('/')
        obj = local(g.one(r, K + 'relationObject'))
        got[(sub[0], sub[1])].append((int(g.one(r, K + 'rank')), obj, g.one(r, K + 'distanceM'), rid))
    for key in sorted(set(expected) | set(got)):
        exp = expected.get(key, [])
        gg = sorted(got.get(key, []))
        idk = key[0] + '/' + key[1]
        eo = [pid for _, pid in exp]
        go = [o for _, o, _, _ in gg]
        if not exp and not gg:
            pass
        elif eo == go:
            A.rec('relations', 'nearby_parking.set_and_rank(top3 within 300 m)', idk, 'norm',
                  norm='recomputed: haversine R=6371008.8 on raw coordinates rounded to 6 dp')
        elif set(eo) == set(go):
            A.rec('relations', 'nearby_parking.set_and_rank(top3 within 300 m)', idk, 'mm', eo, go, note='same set, different order')
        else:
            A.rec('relations', 'nearby_parking.set_and_rank(top3 within 300 m)', idk, 'mm', eo, go)
        ed = {pid: d for d, pid in exp}
        for rank, o, dist, rid in gg:
            if o in ed:
                e1 = Decimal(repr(ed[o])).quantize(Decimal('0.1'), ROUND_HALF_UP)
                if Decimal(dist) == e1:
                    A.rec('relations', 'nearby_parking.distanceM', rid, 'norm', norm='recomputed, rounded to 0.1 m')
                elif abs(Decimal(dist) - Decimal(repr(ed[o]))) <= Decimal('0.051'):
                    A.rec('relations', 'nearby_parking.distanceM', rid, 'norm', norm='recomputed, within 0.05 m (rounding tie)')
                else:
                    A.rec('relations', 'nearby_parking.distanceM', rid, 'mm', '%.3f' % ed[o], dist, note=idk + ' -> ' + o)
            else:
                A.rec('relations', 'nearby_parking.distanceM', rid, 'mm', None, dist, note=idk + ' -> ' + o + ' not within 300 m by recomputation')
        # condition node
        src, i = key
        c = P(src, i) + '/condition/PUBLIC_PARKING_WITHIN_300M'
        gr, gs_ = local(g.one(c, K + 'reasonCode')), local(g.one(c, K + 'conditionStatus'))
        e = ('PARKING_CANDIDATE_CRS_UNVERIFIED', 'INDETERMINATE') if exp else ('PARKING_NO_CANDIDATE', 'NO_INFORMATION')
        A.rec('relations', 'condition.PUBLIC_PARKING_WITHIN_300M(reason,status)', idk, 'norm' if (gr, gs_) == e else 'mm',
              'recomputed candidates=%d' % len(exp), str((gr, gs_)),
              norm='>=1 parking within 300 m -> CANDIDATE_CRS_UNVERIFIED/INDETERMINATE; none -> NO_CANDIDATE/NO_INFORMATION',
              note='expected ' + str(e))
    info['relations'] = {'relation_nodes': len(rel_ids), 'subjects_with_coordinates': len(subj_xy),
                         'parking_with_coordinates': len(pk_xy),
                         'pairs_within_5cm_of_300m_boundary': near_boundary,
                         'subject_sources': dict(Counter(k[0] for k in got))}

    # ============================================================ Match candidates
    cand_ids = g.ids(B + 'candidate/')
    import difflib
    sim_hits = Counter()
    cand_vs6 = []
    sim1_diff = []
    for cid in cand_ids:
        c = B + 'candidate/' + cid
        l, r = local(g.one(c, K + 'candidateLeft')), local(g.one(c, K + 'candidateRight'))
        kl, kr = ('tourapi', l), ('foodservice', r)
        if kl in subj_xy and kr in subj_xy:
            gd = g.one(c, K + 'distanceM')
            # observed: candidates use the UNROUNDED raw coordinates (relations use 6 dp)
            d_full = haversine(float(tour[l]['mapy']), float(tour[l]['mapx']), float(food[r]['SITE_Y']), float(food[r]['SITE_X']))
            d_6 = haversine(*subj_xy[kl], *subj_xy[kr])
            if Decimal(repr(d_full)).quantize(Decimal('0.1'), ROUND_HALF_UP) == Decimal(gd):
                A.rec('candidates', 'match.distanceM', cid, 'norm', norm='recomputed: haversine on unrounded raw coordinates, rounded to 0.1 m')
            else:
                A.rec('candidates', 'match.distanceM', cid, 'mm', '%.3f' % d_full, gd, note=l + ' ~ ' + r)
            if Decimal(repr(d_6)).quantize(Decimal('0.1'), ROUND_HALF_UP) != Decimal(gd):
                cand_vs6.append({'candidate': cid, 'graph_distanceM': gd, 'from_graph_6dp_coordinates': round(d_6, 3)})
        else:
            A.rec('candidates', 'match.distanceM', cid, 'nc')
        if g.one(c, K + 'nameSimilarity') in ('1.0', '1') and tour[l]['title'] != food[r]['BSSH_NM']:
            sim1_diff.append({'candidate': cid, 'tourapi_title': tour[l]['title'], 'foodservice_name': food[r]['BSSH_NM']})
        # name similarity: the rule is not stated in the workbook; two guesses are tried and only reported
        gs_ = Decimal(g.one(c, K + 'nameSimilarity'))
        a, b = tour[l]['title'], food[r]['BSSH_NM']
        for label, x, y in (('difflib_raw', a, b), ('difflib_nospace', re.sub(r'\s+', '', a), re.sub(r'\s+', '', b))):
            if abs(Decimal(repr(round(difflib.SequenceMatcher(None, x, y).ratio(), 4))) - gs_) <= Decimal('0.00005'):
                sim_hits[label] += 1
        A.rec('candidates', 'match.nameSimilarity', cid, 'nc')
    info['candidates'] = {'nodes': len(cand_ids),
                          'nameSimilarity_guess_hits(not a verification)': dict(sim_hits),
                          'distance_not_reproducible_from_the_6dp_coordinates_published_in_graph': cand_vs6,
                          'nameSimilarity_1.0_but_raw_names_differ': sim1_diff}

    # ============================================================ Dataset catalogue
    cat = {r['dataset_id']: r for r in cload(RAW['datasets'])}
    ds_info = []
    for d in g.ids(B + 'dataset/'):
        n = B + 'dataset/' + d
        r = cat.get(d)
        if r is None:
            A.rec('catalog', 'dataset.id_in_datasets.csv', d, 'mm', None, d, note='dataset node not in data/metadata/datasets.csv')
            ds_info.append({'dataset': d, 'graph_name': g.one(n, S + 'name'), 'in_catalog': False})
            continue
        A.rec('catalog', 'dataset.id_in_datasets.csv', d, 'eq')
        A.text('catalog', 'dataset.name(title)', d, r['title'], g.one(n, S + 'name'))
        pub = g.one(n, S + 'publisher')
        A.text('catalog', 'dataset.publisher(provider)', d, r['provider'], g.one(pub, S + 'name') if pub else None)
        gu = g.one(n, S + 'url')
        if gu is None:
            A.rec('catalog', 'dataset.url(portal_url)', d, 'nc')
        else:
            A.text('catalog', 'dataset.url(portal_url)', d, r['portal_url'], gu)
    info['catalog'] = {'file': RAW['datasets'], 'note': 'datasets.csv is project metadata, not a raw download',
                       'dataset_nodes_not_in_catalog': ds_info,
                       'catalog_rows_without_dataset_node': sorted(set(cat) - set(g.ids(B + 'dataset/')))}

    # ============================================================ Events and trip (full dump + basis)
    fest = cload(RAW['festivals'])
    info['festivals_raw'] = {'file': RAW['festivals'], 'rows': len(fest)}

    def basis_for_place(cid, p, o):
        it = tour.get(cid, {})
        ln = p.rsplit('/', 1)[-1].rsplit('#', 1)[-1]
        if p == S + 'name':
            return 'raw TourAPI title' if o == it.get('title') else 'NOT in raw record'
        if p == S + 'telephone':
            return 'raw TourAPI tel' if o == it.get('tel') else ('raw TourAPI tel after ws' if o == ws(it.get('tel')) else 'NOT in raw record')
        if p == S + 'latitude':
            return 'raw TourAPI mapy rounded to 6 dp' if it.get('mapy') and Decimal(repr(round(float(it['mapy']), 6))) == Decimal(o) else 'NOT in raw record'
        if p == S + 'longitude':
            return 'raw TourAPI mapx rounded to 6 dp' if it.get('mapx') and Decimal(repr(round(float(it['mapx']), 6))) == Decimal(o) else 'NOT in raw record'
        if p == S + 'postalCode':
            return 'raw TourAPI zipcode' if o == it.get('zipcode') else 'NOT in raw record'
        if p == K + 'category':
            return 'derived from raw contenttypeid=' + str(it.get('contenttypeid'))
        if p == K + 'inAdminArea':
            return 'derived from raw address (legal-dong lookup)'
        if p in (RDF_TYPE,):
            return 'typing (modelling decision)'
        if p == K + 'placeStatus':
            return 'no raw field: TourAPI list items carry no status'
        if p == K + 'crsStatus':
            return 'no raw field: asserted about the API, not in the record'
        if p == DCT + 'identifier':
            return 'built from raw contentid'
        return 'structural link / derived node (' + ln + ')'

    ev_out = []
    for f in fest:
        e = B + 'event/' + f['id']
        cid = f['content_id']
        it = tour.get(cid)
        block = OrderedDict(event=f['id'], content_id=cid, festival_csv_row=f,
                            raw_tourapi_record=it, event_node_exists=e in g.spo)
        tl = []
        for p, o, k in g.triples(e):
            if p == S + 'name':
                b = []
                if o == f['name']:
                    b.append('festival CSV name')
                if it and o == it['title']:
                    b.append('raw TourAPI title')
                bs = ' + '.join(b) if b else 'NOT in raw'
            elif p == DCT + 'identifier':
                bs = 'festival CSV id' if o == f['id'] else 'NOT in raw'
            elif p in (S + 'location', PROV + 'wasDerivedFrom'):
                bs = 'link built from festival CSV content_id' if o.endswith('/' + cid) else 'NOT in raw'
            elif p == RDF_TYPE:
                bs = 'typing (raw contenttypeid=%s)' % (it or {}).get('contenttypeid')
            else:
                bs = 'UNEXPECTED predicate - no raw basis identified'
            tl.append({'p': p, 'o': o, 'kind': k, 'basis': bs})
        block['event_triples'] = tl
        pl = []
        pn = P('tourapi', cid)
        for p, o, k in g.triples(pn):
            pl.append({'p': p, 'o': o, 'kind': k, 'basis': basis_for_place(cid, p, o)})
        an = g.one(pn, S + 'address')
        for p, o, k in g.triples(an) if an else []:
            if p == S + 'name':
                b = 'raw TourAPI addr1(+addr2)' if it and o in (tour_addr(it), ws(tour_addr(it))) else 'NOT in raw record'
            else:
                b = basis_for_place(cid, p, o)
            pl.append({'p': 'address/' + p, 'o': o, 'kind': k, 'basis': b})
        block['place_triples'] = pl
        block['source_record_triples'] = [{'p': p, 'o': o, 'kind': k} for p, o, k in g.triples(SR('tourapi', cid))]
        # anything from the CSV's unsourced columns present anywhere in the event/place/source nodes?
        lit = {o for n in (e, pn, an, SR('tourapi', cid)) if n for _, o, k in g.triples(n) if k.startswith('literal')}
        block['csv_values_asserted_in_graph'] = {c: (f[c] in lit) for c in ('start', 'end', 'venue', 'desc', 'emoji') if f[c]}
        ev_out.append(block)
        # checks into the totals
        A.text('events', 'event.name vs raw TourAPI title', f['id'], (it or {}).get('title'), g.one(e, S + 'name'))
        A.text('events', 'event.name vs festival CSV name', f['id'], f['name'], g.one(e, S + 'name'))
        for c in ('start', 'end', 'venue', 'desc'):
            if f[c]:
                A.rec('events', 'unsourced festival CSV value absent from graph', f['id'] + ':' + c,
                      'mm' if f[c] in lit else 'eq', f[c], f[c] if f[c] in lit else None,
                      note='value with no official source is asserted')
    info['events'] = ev_out
    info['event_nodes_in_graph'] = g.ids(B + 'event/')
    info['event_like_predicates_anywhere_in_graph'] = {
        p: g.pred_count.get(S + p, 0) for p in ('startDate', 'endDate', 'itinerary', 'description', 'eventSchedule',
                                               'duration', 'subEvent', 'organizer', 'containsPlace')}
    trips = []
    for t in g.ids(B + 'trip/tourapi/'):
        n = B + 'trip/tourapi/' + t
        it = tour.get(t)
        tl = []
        for p, o, k in g.triples(n):
            if p == S + 'name':
                bs = 'raw TourAPI title' if it and o == it['title'] else 'NOT in raw'
            elif p == DCT + 'identifier':
                bs = 'raw contentid' if o == t else 'NOT in raw'
            elif p in (DCT + 'spatial', PROV + 'wasDerivedFrom'):
                bs = 'link built from contentid'
            elif p == RDF_TYPE:
                bs = 'typing (raw contenttypeid=%s)' % (it or {}).get('contenttypeid')
            else:
                bs = 'UNEXPECTED predicate - no raw basis identified'
            tl.append({'p': p, 'o': o, 'kind': k, 'basis': bs})
        pl = [{'p': p, 'o': o, 'kind': k, 'basis': basis_for_place(t, p, o)} for p, o, k in g.triples(P('tourapi', t))]
        an = g.one(P('tourapi', t), S + 'address')
        for p, o, k in g.triples(an) if an else []:
            b = ('raw TourAPI addr1(+addr2)' if it and o in (tour_addr(it), ws(tour_addr(it))) else 'NOT in raw record') \
                if p == S + 'name' else basis_for_place(t, p, o)
            pl.append({'p': 'address/' + p, 'o': o, 'kind': k, 'basis': b})
        trips.append(OrderedDict(trip=t, raw_tourapi_record=it, trip_triples=tl, place_triples=pl))
        A.text('events', 'trip.name vs raw TourAPI title', t, (it or {}).get('title'), g.one(n, S + 'name'))
    info['trips'] = trips
    info['tourapi_type15_25_in_graph'] = {
        ct: sorted(i for i in gset if i in tour and tour[i]['contenttypeid'] == ct) for ct in ('15', '25')}
    info['type15_without_event_node'] = sorted(set(info['tourapi_type15_25_in_graph']['15']) - {f['content_id'] for f in fest if (B + 'event/' + f['id']) in g.spo})

    # ============================================================ Statements with no raw / workbook basis found
    def examples(pred, cls_prefix=None, value=None):
        out = []
        n = 0
        for s in g.subjects:
            if cls_prefix and not s.startswith(B + cls_prefix):
                continue
            for o in g.spo[s].get(pred, []):
                if value is not None and str(o) != value:
                    continue
                n += 1
                if len(out) < 3 and s[len(B):] not in out:
                    out.append(s[len(B):])
        return n, out
    untraced = []
    for label, pred, pref, val, why in [
        ('kogdt:cleanRowSha1', K + 'cleanRowSha1', None, None,
         'hash of an intermediate (clean) row; cannot be recomputed from raw files'),
        ('kogdt:cleanRowId', K + 'cleanRowId', None, None,
         'refers to an intermediate file; value equals the raw key in every case checked, but the thing it names is not raw'),
        ('kogdt:observationId', K + 'observationId', None, None, 'opaque id of an intermediate observation row'),
        ('kogdt:observationCount', K + 'observationCount', None, None, 'counts rows of an intermediate file'),
        ('kogdt:resolutionRule', K + 'resolutionRule', None, None, 'process label, no raw field'),
        ('kogdt:conflict', K + 'conflict', None, None, 'process label, no raw field'),
        ('kogdt:lifecycle (PRESENT)', K + 'lifecycle', None, None,
         'no raw field says a record is "present"; for foodservice it coincides with empty CLSBIZ_DT, other sources have no such field'),
        ('kogdt:placeStatus ACTIVE on TourAPI places', K + 'placeStatus', 'place/tourapi/', None,
         'TourAPI list items have no operating-status field'),
        ('kogdt:placeStatus ACTIVE on parking places', K + 'placeStatus', 'place/parking/', None,
         'the parking file has no operating-status column'),
        ('kogdt:crsStatus declared_wgs84 (TourAPI)', K + 'crsStatus', 'place/tourapi/', None,
         'nothing in the raw JSON declares a CRS; rests on API documentation that is not in the repository data'),
        ('kogdt:nameSimilarity', K + 'nameSimilarity', None, None, 'similarity rule is not stated in the workbook; not recomputable'),
        ('kogdt:confidenceGrade', K + 'confidenceGrade', None, None, 'grading rule is not stated in the workbook'),
        ('kogdt:ambiguous', K + 'ambiguous', None, None, 'rule is not stated in the workbook'),
        ('schema:name of dataset/BARRIERFREE-GUNSAN', S + 'name', 'dataset/BARRIERFREE-GUNSAN', None,
         'label does not occur in datasets.csv or in the raw file'),
        ('schema:name of organization nodes', S + 'name', 'organization/', None,
         'from datasets.csv provider column (project metadata, typed by hand), not from raw files'),
        ('schema:url of dataset nodes', S + 'url', 'dataset/', None, 'from datasets.csv (project metadata), not from raw files'),
        ('candidate dcterms:identifier', DCT + 'identifier', 'candidate/', None, 'opaque hash id'),
        ('relation dcterms:identifier', DCT + 'identifier', 'relation/', None, 'opaque hash id'),
    ]:
        n, ex = examples(pred, pref, val)
        untraced.append({'statement': label, 'count': n, 'examples': ex, 'why': why})
    info['statements_without_raw_basis'] = untraced

    # ============================================================ barrier-free exclusion diagnostics
    bx = info['barrierfree_raw']['coordinate_box_in_graph']

    def in_box(r):
        return bx['lat_min'] <= float(r['faclLat']) <= bx['lat_max'] and bx['lng_min'] <= float(r['faclLng']) <= bx['lng_max']
    generic = re.compile(r'(빌딩|근린생활시설|근,생|소매점|^일반음식점|^1동$|문화및집회시설|GS25|CU |세븐일레븐|이마트24|약품|약국)')
    diag = Counter()
    unexplained = []
    for r in excl:
        zero = float(r['faclLat']) == 0.0 and float(r['faclLng']) == 0.0
        if zero:
            diag['coordinates are 0.0, 0.0'] += 1
        elif not in_box(r):
            diag['coordinates outside the lat/lng range of the rows that are in the graph'] += 1
        elif generic.search(r['faclNm']):
            diag['coordinates plausible; name is a building/land-use/convenience-store/pharmacy style label (my pattern)'] += 1
        else:
            diag['not explained by either test'] += 1
            unexplained.append({'faclInfId': r['faclInfId'], 'faclNm': r['faclNm'], 'lcMnad': r['lcMnad']})
    info['barrierfree_raw']['not_in_graph_diagnosis(my own tests, not the generator rule)'] = dict(diag)
    info['barrierfree_raw']['not_in_graph_unexplained'] = unexplained
    info['barrierfree_raw']['in_graph_same_name_and_address_twice'] = sorted(
        [r['faclInfId'], r['faclNm'], r['lcMnad']] for r in incl if dup[(r['faclNm'], r['lcMnad'])] > 1)

    # ============================================================ raw quirks carried into the graph verbatim
    quirks = Counter()
    for src, rows_, namef, addrf in (('foodservice', [food[i] for i in place_ids['foodservice'] if i in food], 'BSSH_NM', 'LOCP_ADDR'),
                                     ('parking', [park[i] for i in place_ids['parking'] if i in park], 'name', 'address'),
                                     ('barrierfree', incl, 'faclNm', 'lcMnad')):
        for r in rows_:
            for lab, v in (('name', r[namef]), ('address', r[addrf])):
                if v != ws(v):
                    quirks[src + '.' + lab + ' not whitespace-clean in raw (kept verbatim in graph)'] += 1
    for i in place_ids['tourapi']:
        if i in tour:
            if tour[i]['title'] != ws(tour[i]['title']):
                quirks['tourapi.name not whitespace-clean in raw (kept verbatim in graph)'] += 1
            if tour_addr(tour[i]) != ws(tour_addr(tour[i])):
                quirks['tourapi.address not whitespace-clean in raw (kept verbatim in graph)'] += 1
            if '군산시' in tour_addr(tour[i]) and not tour_addr(tour[i]).startswith('전북특별자치도 군산시'):
                quirks['tourapi.address does not start with 전북특별자치도 군산시'] += 1
    info['raw_quirks_kept_verbatim'] = dict(quirks)

    # ============================================================ place typing crosstab
    xt = Counter()
    for src in place_ids:
        for i in place_ids[src]:
            p = P(src, i)
            types = sorted(('kogdt:' if t.startswith(K) else 'schema:' if t.startswith(S) else '') + local(t)
                           for t in g.all(p, RDF_TYPE))
            xt[(src, str(local(g.one(p, K + 'category'))), '+'.join(types))] += 1
    info['place_type_crosstab(source,category,rdf:types)'] = [
        {'source': a, 'category': b, 'types': c, 'places': n} for (a, b, c), n in sorted(xt.items())]

    # ============================================================ workbook vs graph
    wbinfo = OrderedDict()
    try:
        import openpyxl
        wb = openpyxl.load_workbook('docs/data_design/GDT_매핑어휘표.xlsx', read_only=True, data_only=True)
        type_count = Counter()
        for s_ in g.subjects:
            for t in g.spo[s_].get(RDF_TYPE, []):
                type_count[str(t)] += 1
        diffs = []
        for r in wb['신규정의(kogdt)'].iter_rows(min_row=2, values_only=True):
            term, uri, kind = r[0], r[1], r[2]
            if not uri or not str(uri).startswith('http'):
                continue
            try:
                wn, wv = int(r[5]), int(r[6])
            except (TypeError, ValueError):
                continue
            if kind == '클래스':
                gc = type_count.get(uri, 0)
                if gc != wn:
                    diffs.append({'term': term, 'workbook_column': 'JSON-LD 노드 수', 'workbook': wn, 'graph_instances': gc})
            else:
                gc = g.pred_count.get(uri, 0)
                if gc != wv:
                    diffs.append({'term': term, 'workbook_column': 'JSON-LD 값 수', 'workbook': wv, 'graph_triples': gc})
        wbinfo["sheet '신규정의(kogdt)': counts that differ from the graph"] = diffs
        cls = []
        gcat = Counter()
        for (a, b, c), n in xt.items():
            gcat[b] += n
        gtypes = defaultdict(set)
        for (a, b, c), n in xt.items():
            gtypes[b].update(x.split(':', 1)[1] for x in c.split('+') if x.startswith('schema:'))
        for r in wb['클래스 매핑'].iter_rows(min_row=3, values_only=True):
            if not r[0] or not str(r[0]).startswith('kogdt:'):
                break
            cat_ = str(r[0]).split(':')[1]
            prop = str(r[4]).split(':')[1]
            row = {'category': cat_, 'workbook_places': r[1], 'graph_places': gcat.get(cat_, 0),
                   'workbook_proposed_class': prop, 'graph_types': sorted(gtypes.get(cat_, []))}
            row['count_differs'] = str(r[1]) != str(gcat.get(cat_, 0))
            row['proposed_class_not_on_place_nodes'] = prop not in gtypes.get(cat_, set())
            cls.append(row)
        wbinfo["sheet '클래스 매핑' part A vs graph"] = cls
        wbinfo["sheet '클래스 매핑': graph categories missing from the sheet"] = sorted(
            set(gcat) - {c['category'] for c in cls})
        notes = []
        for i, r in enumerate(wb['매핑어휘표'].iter_rows(values_only=True), 1):
            if i == 1 or not r[9]:
                continue
            terms = [t.strip().lstrip('⊑').strip() for t in re.split(r'[\n/]', str(r[9])) if ':' in t]
            status = str(r[14] or '')
            exp = {'schema': S, 'kogdt': K, 'dcterms': DCT, 'prov': PROV, 'skos': SKOS,
                   'koad': 'http://vocab.datahub.kr/def/administrative-division/', 'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'}
            for t in terms:
                pre, loc = t.split(':', 1)
                if pre not in exp:
                    continue
                u = exp[pre] + loc
                present = g.pred_count.get(u, 0) + type_count.get(u, 0) + (1 if u in g.spo else 0) + (1 if u in g.iri_objects else 0)
                if status == '반영됨' and not present:
                    notes.append({'row': i, 'dataset': r[1], 'column': r[2], 'term': t, 'workbook_says': status,
                                  'graph': 'term does not occur anywhere in the graph (predicate, class, subject or object)'})
            remark = str(r[17] or '')
            if status == '반영됨' and '그래프에는 아직 없음' in remark:
                notes.append({'row': i, 'dataset': r[1], 'column': r[2], 'term': str(r[9]).split('\n')[0],
                              'workbook_says': "column '그래프 반영' = 반영됨 but 비고 says '그래프에는 아직 없음'",
                              'graph': 'present' })
        wbinfo["sheet '매핑어휘표': rows whose status disagrees with the graph"] = notes
        wbinfo['row 76 says admin nodes are created only for codes used by places'] = {
            'admin_nodes_in_graph': len(admin_ids), 'referenced_by_a_place': len(used)}
        wbinfo['row 9 / 신규정의: every TourAPI place has inAdminArea?'] = {
            'tourapi_places': len(place_ids['tourapi']),
            'with_inAdminArea': sum(1 for i in place_ids['tourapi'] if g.one(P('tourapi', i), K + 'inAdminArea'))}
        wbinfo['row 5 (TourAPI address) and rows 45/60 say R09 whitespace clean-up; graph strings'] = \
            'identical to raw in every case (no whitespace normalisation was needed or applied); see raw_quirks_kept_verbatim'
        wbinfo['row 8/46/61 say "소수 6자리 반올림"'] = 'graph follows binary float round(); see rounding_notes for ties rounded down'
    except Exception as e:  # workbook unreadable -> say so, do not guess
        wbinfo['error'] = repr(e)
    info['workbook_vs_graph'] = wbinfo

    # predicate inventory vs. what this audit covers
    info['predicate_counts'] = dict(sorted(g.pred_count.items(), key=lambda kv: (-kv[1], kv[0])))

    # ============================================================ write outputs
    totals = OrderedDict()
    grand = Counter()
    for src, fields in A.res.items():
        t = Counter()
        for f, v in fields.items():
            for k in ('compared', 'equal', 'equal_after_norm', 'mismatched', 'not_checkable'):
                t[k] += v[k]
                grand[k] += v[k]
        totals[src] = dict(t)
    totals['ALL'] = dict(grand)
    out = OrderedDict(
        description='Independent raw -> graph audit of data/rdf/gdt.ttl',
        tiers=__doc__.split('Comparison tiers (per value)')[1].strip(),
        totals=totals, per_source_field=A.res, rounding_notes=dict(A.norm_counts),
        rounding_tie_examples=[dict(source=a, id=b, field=c, raw=d, graph=e) for a, b, c, d, e in sorted(A.tie_examples)[:10]],
        mismatch_categories=[], info=info)
    cats = defaultdict(list)
    for m in A.mm:
        note = m[5]
        if m[2].endswith('distanceM'):
            note = 'recomputed distance differs' if m[3] else 'pair not within 300 m by recomputation'
        cats[(m[0], m[2], note.split(' gives ')[0].split('expected ')[0][:60])].append(m)
    for (src, field, note), rows in sorted(cats.items()):
        out['mismatch_categories'].append({'source': src, 'field': field, 'note': note, 'count': len(rows),
                                           'examples': [{'id': r[1], 'raw': r[3], 'graph': r[4], 'note': r[5]} for r in rows[:3]]})
    with open(os.path.join(HERE, 'results.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    with open(os.path.join(HERE, 'mismatches.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['source', 'id', 'field', 'raw_value', 'graph_value', 'note'])
        for m in sorted(A.mm):
            w.writerow(m)

    # ---- console summary
    print('graph triples:', g.n)
    print('%-14s %9s %9s %9s %9s %9s' % ('source', 'compared', 'equal', 'eq_norm', 'MISMATCH', 'not_chk'))
    for src, t in totals.items():
        print('%-14s %9d %9d %9d %9d %9d' % (src, t.get('compared', 0), t.get('equal', 0), t.get('equal_after_norm', 0),
                                             t.get('mismatched', 0), t.get('not_checkable', 0)))
    print()
    for src, fields in A.res.items():
        for f, v in fields.items():
            nn = '; '.join('%s=%d' % kv for kv in v['normalisations'].items())
            print('  %-13s %-62s cmp=%-6d eq=%-6d norm=%-6d MM=%-5d nc=%-5d %s' % (
                src, f[:62], v['compared'], v['equal'], v['equal_after_norm'], v['mismatched'], v['not_checkable'], nn))
    print()
    print('mismatch categories:')
    for c in out['mismatch_categories']:
        print('  [%d] %s | %s | %s' % (c['count'], c['source'], c['field'], c['note']))
        for e in c['examples']:
            print('       %s  raw=%r  graph=%r  %s' % (e['id'], e['raw'][:90], e['graph'][:90], e['note'][:110]))
    print()
    print('rounding notes:', dict(A.norm_counts))
    print('wrote results.json, mismatches.csv (%d mismatch rows)' % len(A.mm))


if __name__ == '__main__':
    main()
