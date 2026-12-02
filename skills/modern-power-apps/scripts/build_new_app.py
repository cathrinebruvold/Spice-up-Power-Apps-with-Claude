#!/usr/bin/env python3
"""Build a .msapp to import in make.powerapps.com (Apps > Import app > .msapp file) from pa.yaml files.

usage:
  build_new_app.py <yaml dir> <out.msapp> --name "App name" [--brand "#1F5FAD"] [--font "'Segoe UI', sans-serif"]
                 [--layout tablet|phone] [--description "..."] [--screens A,B] [--template other.msapp]

<yaml dir> holds App.pa.yaml (Formulas, optional OnStart, StartScreen) and one *.pa.yaml per screen
(top key `Screens:`). Control JSON is cloned from a template .msapp (default: ../assets/base.msapp), so only
control types that exist in the template can be used. Any Studio-saved .msapp can serve as --template.
"""
import argparse, collections, copy, datetime, io, json, os, re, struct, sys, uuid, zipfile
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('ydir'); ap.add_argument('out')
ap.add_argument('--name', required=True)
ap.add_argument('--brand', default='#1F5FAD', help='theme base colour: primary buttons, focus, toggles')
ap.add_argument('--font', default="'Segoe UI', 'Open Sans', sans-serif")
ap.add_argument('--layout', choices=['tablet', 'phone'], default='tablet')
ap.add_argument('--description', default='')
ap.add_argument('--screens', default='', help='comma-separated screen order (default: StartScreen first, then A-Z)')
ap.add_argument('--template', action='append', help='template .msapp (repeatable; the first one also supplies the app/screen parts). Default: assets/base.msapp')
a = ap.parse_args()
a.template = a.template or [os.path.join(HERE, '..', 'assets', 'base.msapp')]

TYPE_MAP = {'GroupContainer': 'groupContainer', 'Label': 'label', 'Rectangle': 'rectangle', 'ModernButton': 'modernButton',
            'ModernIcon': 'modernIcon', 'ModernTextInput': 'modernTextInput', 'ModernToggle': 'modernToggle',
            'ModernDropdown': 'modernDropdown', 'ModernCombobox': 'modernCombobox', 'Gallery': 'gallery',
            'HtmlViewer': 'htmlViewer', 'ModernText': 'modernText', 'Image': 'image', 'ModernCheckbox': 'modernCheckbox'}
VARIANT_MAP = {('GroupContainer', 'AutoLayout'): 'horizontalAutoLayoutContainer',
               ('GroupContainer', 'ManualLayout'): 'manualLayoutContainer', ('Gallery', 'Vertical'): 'galleryVertical'}
LAYOUT_CHILD = ['FillPortions', 'AlignInContainer', 'LayoutMinWidth', 'LayoutMinHeight', 'LayoutMaxWidth', 'LayoutMaxHeight']
DYN_DEFAULTS = {'FillPortions': '1', 'AlignInContainer': 'AlignInContainer.SetByContainer', 'LayoutMinWidth': '0',
                'LayoutMinHeight': '0', 'LayoutMaxWidth': '0', 'LayoutMaxHeight': '0'}
# App-specific text/behaviour is never copied from the template's controls
NEUTRAL = {'Text': '""', 'Tooltip': '""', 'AccessibleLabel': '""', 'Default': '""', 'Placeholder': '""', 'HtmlText': '""',
           'Label': '""', 'OnSelect': 'false', 'OnChange': 'false', 'OnCheck': 'false', 'OnUncheck': 'false',
           'Items': 'CustomGallerySample', 'ItemDisplayText': 'ThisItem.Value', 'ValidationState': '"None"',
           '#CopilotOverlayLabel': '"Filtered"'}
# Same idea where the reset value depends on the control type (Default is text, a record or a boolean)
NEUTRAL_BY_TYPE = {('modernDropdown', 'Default'): 'Blank()', ('modernToggle', 'Default'): 'false',
                   ('modernCombobox', 'DefaultSelectedItems'): 'Blank()'}

def fx(v):
    v = str(v)
    return v[1:] if v.startswith('=') else v

def ctl(body):
    """'GroupContainer@1.5.0' -> 'GroupContainer' (the version is taken from the template)."""
    return body['Control'].split('@')[0]

# ---------------------------------------------------------------- read + check the YAML
errors = []
def load(fn):
    try:
        return yaml.safe_load(open(os.path.join(a.ydir, fn), encoding='utf-8'))
    except yaml.YAMLError as e:
        print('NOT BUILT:'); [print('  ' + x) for x in errors]
        print(f'  {fn}: YAML does not parse: {str(e).splitlines()[0]} ({getattr(e, "problem_mark", "")})'); sys.exit(1)
for fn in sorted(os.listdir(a.ydir)):
    if not fn.endswith('.pa.yaml'): continue
    for i, line in enumerate(open(os.path.join(a.ydir, fn), encoding='utf-8'), 1):
        m = re.match(r'\s*[\w#]+: =(.*)$', line)          # single-line formula: no ':' or '#' allowed
        if m and (':' in m.group(1) or '#' in m.group(1)):
            errors.append(f'{fn}:{i} single-line formula contains ":" or "#", use a |- block: {line.strip()}')
app_y = load('App.pa.yaml')['App']['Properties']
start = fx(app_y['StartScreen'])
screens = []
for fn in sorted(os.listdir(a.ydir)):
    if fn.endswith('.pa.yaml') and fn != 'App.pa.yaml':
        for sn, sb in load(fn)['Screens'].items(): screens.append((sn, sb, fn))
if a.screens:
    order = [s.strip() for s in a.screens.split(',')]
    screens.sort(key=lambda s: order.index(s[0]) if s[0] in order else 999)
else:
    screens.sort(key=lambda s: (s[0] != start, s[0]))
if start not in [s[0] for s in screens]: errors.append(f'StartScreen {start} has no screen file')
seen = collections.Counter()
def walk_names(children):
    for ch in children or []:
        for n, b in ch.items():
            seen[n] += 1
            if ctl(b) not in TYPE_MAP: errors.append(f'{n}: unsupported control {b["Control"]}')
            walk_names(b.get('Children'))
for sn, sb, _ in screens: seen[sn] += 1; walk_names(sb.get('Children'))
errors += [f'control name used {c} times: {n}' for n, c in seen.items() if c > 1]

# ---------------------------------------------------------------- template library
refs = [zipfile.ZipFile(t) for t in a.template]
ref = refs[0]
def rjson(n, z=None): return json.loads((z or ref).read(n).decode('utf-8-sig'))
lib = collections.defaultdict(list); cat = {}; screens_ref = []; app_ref = None
have = set(); own_names = set()
used_templates = {}                              # control template definitions, first template wins
for ti, rz in enumerate(refs):
  for t in rjson('References\\Templates.json', rz)['UsedTemplates']: used_templates.setdefault(t['Name'], t)
  for n in rz.namelist():
    if n.startswith('Controls\\'):
        top = rjson(n, rz)['TopParent']
        if top['Template']['Name'] == 'appinfo':
            for r in top['Rules']:                # names the template app defines itself (tokens, UDFs)
                if r['Property'] == 'Formulas':
                    own_names.update(re.findall(r'(?m)^\s*([A-Za-z_]\w*)\s*(?:\([^)]*\)\s*:\s*\w+\s*)?=', r['InvariantScript']))
            if ti == 0: app_ref = top
            continue
        if ti == 0: screens_ref.append(top)
        def walk(c):
            k = (c['Template']['Name'], c.get('VariantName', ''))
            if not (ti > 0 and k in have): lib[k].append(c)   # later templates only add types the earlier ones lack
            for r in c['Rules']: cat.setdefault(r['Property'], r['Category'])
            for ch in c.get('Children', []): walk(ch)
        for ch in top.get('Children', []): walk(ch)
  have = set(lib)
screen_ref = max(screens_ref, key=lambda s: len(s['Rules']))
gal_tpl_ref = lib[('galleryTemplate', '')][0] if lib[('galleryTemplate', '')] else None

def keyof(body):
    c, v = ctl(body), body.get('Variant', '')
    t = TYPE_MAP[c]
    return (t, VARIANT_MAP.get((c, v), v if t != 'groupContainer' else 'horizontalAutoLayoutContainer'))
def check_types(children):
    for ch in children or []:
        for n, b in ch.items():
            if ctl(b) in TYPE_MAP and keyof(b) not in lib:
                errors.append(f'{n}: template has no {b["Control"]} {b.get("Variant", "")}. Available: '
                              + ', '.join(sorted({f"{k[0]} {k[1]}".strip() for k in lib if k[0] != "galleryTemplate"})))
            check_types(b.get('Children'))
for sn, sb, _ in screens: check_types(sb.get('Children'))
if errors:
    print('NOT BUILT:'); [print('  ' + e) for e in errors]; sys.exit(1)

# Property names per control type, collected from Studio-saved apps (rules can be dropped from the template)
try: KNOWN = {k: set(v) for k, v in json.load(open(os.path.join(HERE, '..', 'assets', 'known_properties.json'))).items()}
except OSError: KNOWN = {}
IDENT = re.compile(r'(?<![\w.\'"])([A-Za-z_][A-Za-z0-9_]*)(?=\s*([.(]?))')
SAFE = {'true', 'false', 'Self', 'Parent', 'App', 'Color', 'RGBA', 'ColorFade', 'If', 'Max', 'Min'}
def foreign(script):
    """True when a template value refers to names from the template's own app."""
    s = re.sub(r'"(?:[^"]|"")*"', '""', script); s = re.sub(r"'[^']*'", 'X', s)
    for m in IDENT.finditer(s):
        name, nxt = m.group(1), m.group(2)
        if name in own_names: return True
        if name in SAFE or (nxt in ('.', '(') and name[0].isupper()): continue
        return True
    return False

defaults = {}
def template_defaults(key):
    if key in defaults: return defaults[key]
    inst = lib[key]; base = max(inst, key=lambda c: len(c['Rules']))
    vals = collections.defaultdict(collections.Counter)
    for c in inst:
        for r in c['Rules']: vals[r['Property']][r['InvariantScript']] += 1
    rules = []
    for r in base['Rules']:
        p = r['Property']
        if (key[0], p) in NEUTRAL_BY_TYPE: v = NEUTRAL_BY_TYPE[(key[0], p)]
        elif p in NEUTRAL or p.startswith('On'): v = NEUTRAL.get(p, 'false')
        else: v = vals[p].most_common(1)[0][0]
        if foreign(v): continue                  # Studio falls back to the control's own default
        # Template controls that sit in a gallery carry Parent.TemplateWidth/TemplateHeight; outside a gallery
        # those names don't exist ("Name isn't valid"), so leave them to Studio's default instead
        if 'TemplateWidth' in v or 'TemplateHeight' in v: continue
        rules.append({'Property': p, 'Category': r['Category'], 'InvariantScript': v, 'RuleProviderType': 'Unknown'})
    defaults[key] = (base, rules); return defaults[key]

def cps(p, script, explicit):
    if not explicit: return p
    return {'InvariantPropertyName': p, 'AutoRuleBindingEnabled': False, 'AutoRuleBindingString': script,
            'NameMapSourceSchema': '?', 'IsLockable': False, 'AFDDataSourceName': ''}

# ---------------------------------------------------------------- build controls
uid = [3]; counts = collections.Counter(); warnings = []
def next_uid(): uid[0] += 1; return str(uid[0])

def build(name, body, parent, parent_auto, index, poi):
    key = keyof(body); tname = key[0]
    base, drules = template_defaults(key)
    props = {k: fx(v) for k, v in (body.get('Properties') or {}).items()}
    c = copy.deepcopy({k: v for k, v in base.items() if k not in ('Children', 'Rules', 'ControlPropertyState', 'DynamicProperties')})
    c.update({'Name': name, 'Parent': parent, 'Index': index, 'PublishOrderIndex': poi[0], 'ControlUniqueId': next_uid(), 'IsLocked': False})
    poi[0] += 1; counts[tname] += 1
    rules = copy.deepcopy(drules)
    known = {r['Property'] for i in lib[key] for r in i['Rules']} | KNOWN.get(tname, set())
    explicit, dyn = set(), {}
    for p, v in props.items():
        if p in LAYOUT_CHILD:
            if parent_auto: dyn[p] = v
            else: warnings.append(f'{name}: {p} ignored (parent is not an auto-layout container)')
            continue
        if p not in known: warnings.append(f'{name}: property {p} is not on the {tname} template (check the name)')
        explicit.add(p)
        for r in rules:
            if r['Property'] == p: r['InvariantScript'] = v; break
        else:
            rules.append({'Property': p, 'Category': 'Behavior' if p.startswith('On') else cat.get(p, 'Design'),
                          'InvariantScript': v, 'RuleProviderType': 'Unknown'})
    for r in rules:                              # stacking order follows sibling order
        if r['Property'] == 'ZIndex' and 'ZIndex' not in explicit: r['InvariantScript'] = str(index + 1)
    c['Rules'] = rules
    c['ControlPropertyState'] = [cps(r['Property'], r['InvariantScript'], r['Property'] in explicit) for r in rules]
    if parent_auto:
        c['HasDynamicProperties'] = True
        c['DynamicProperties'] = [{'PropertyName': p, 'Rule': {'Property': p, 'Category': 'Design',
                                   'InvariantScript': dyn.get(p, DYN_DEFAULTS[p]), 'RuleProviderType': 'Unknown'},
                                   'ControlPropertyState': p} for p in LAYOUT_CHILD]
    else:
        c['HasDynamicProperties'] = False
    is_auto = tname == 'groupContainer' and key[1] == 'horizontalAutoLayoutContainer'
    kids = [build(cn, cb, name, is_auto, i, poi) for i, ch in enumerate(body.get('Children') or []) for cn, cb in ch.items()]
    if tname == 'gallery':                       # every gallery owns a galleryTemplate as its last child
        gt = copy.deepcopy(gal_tpl_ref)
        gt.update({'Name': str(uuid.uuid4()), 'Parent': name, 'Index': len(kids), 'PublishOrderIndex': poi[0], 'ControlUniqueId': next_uid()})
        poi[0] += 1
        gt['Rules'] = [{'Property': 'OnSelect', 'Category': 'Behavior', 'InvariantScript': '', 'RuleProviderType': 'Unknown'}]
        gt['ControlPropertyState'] = [cps('OnSelect', '', True)]; gt['Children'] = []
        counts['galleryTemplate'] += 1; kids.append(gt)
    c['Children'] = kids
    return c

controls = {}
for si, (sn, sb, fn) in enumerate(screens):
    s = copy.deepcopy({k: v for k, v in screen_ref.items() if k not in ('Children', 'Rules', 'ControlPropertyState')})
    s.update({'Name': sn, 'Parent': '', 'Index': si, 'PublishOrderIndex': 0, 'ControlUniqueId': next_uid(), 'IsLocked': False})
    counts['screen'] += 1
    sp = {k: fx(v) for k, v in (sb.get('Properties') or {}).items()}
    rules = []
    for r in screen_ref['Rules']:
        p = r['Property']
        if p in sp: v = sp[p]
        elif p.startswith('On') or foreign(r['InvariantScript']): continue   # unset screen rules are cleared
        else: v = r['InvariantScript']
        rules.append({'Property': p, 'Category': r['Category'], 'InvariantScript': v, 'RuleProviderType': 'Unknown'})
    for p, v in sp.items():
        if p not in {r['Property'] for r in rules}:
            rules.append({'Property': p, 'Category': 'Behavior' if p.startswith('On') else 'Design', 'InvariantScript': v, 'RuleProviderType': 'Unknown'})
    s['Rules'] = rules
    s['ControlPropertyState'] = [cps(r['Property'], r['InvariantScript'], r['Property'] in sp) for r in rules]
    poi = [1]
    s['Children'] = [build(cn, cb, sn, False, i, poi) for i, ch in enumerate(sb.get('Children') or []) for cn, cb in ch.items()]
    controls[s['ControlUniqueId']] = (s, fn)

# ---------------------------------------------------------------- App control
theme = re.sub(r'[^A-Za-z0-9]', '', a.name) or 'AppTheme'
app = copy.deepcopy(app_ref)
set_app = {'Formulas': fx(app_y.get('Formulas', '')), 'StartScreen': start, 'Theme': theme}
if app_y.get('OnStart'): set_app['OnStart'] = fx(app_y['OnStart'])
arules = []
for r in app_ref['Rules']:
    p = r['Property']
    if p == 'OnStart' and 'OnStart' not in set_app: continue
    arules.append({'Property': p, 'Category': r['Category'], 'InvariantScript': set_app.get(p, r['InvariantScript']), 'RuleProviderType': 'Unknown'})
for p, v in set_app.items():
    if p not in {r['Property'] for r in arules}:
        arules.append({'Property': p, 'Category': 'Behavior' if p.startswith('On') else 'Data', 'InvariantScript': v, 'RuleProviderType': 'Unknown'})
app['Rules'] = arules
app['ControlPropertyState'] = [cps(r['Property'], r['InvariantScript'], r['Property'] in ('Formulas', 'StartScreen', 'OnStart')) for r in arules]
counts['appinfo'] += 1; counts['hostControl'] += 1

# ---------------------------------------------------------------- package files
w, h, orient, apptype = (1366, 768, 'landscape', 'DesktopOrTablet') if a.layout == 'tablet' else (640, 1136, 'portrait', 'Phone')
props = rjson('Properties.json'); app_id = str(uuid.uuid4())
order = ['screen', 'groupContainer', 'label', 'rectangle', 'modernText', 'modernButton', 'modernIcon', 'modernTextInput', 'modernToggle',
         'modernCheckbox', 'modernDropdown', 'modernCombobox', 'gallery', 'galleryTemplate', 'htmlViewer', 'image', 'appinfo', 'hostControl']
props.update({'Name': a.name, 'Id': app_id, 'FileID': app_id, 'LocalConnectionReferences': '{}', 'LocalDatabaseReferences': '',
              'AppDescription': a.description, 'DocumentLayoutWidth': w, 'DocumentLayoutHeight': h,
              'DocumentLayoutOrientation': orient, 'DocumentAppType': apptype, 'AppCreationSource': 'AppFromScratch',
              'ParserErrorCount': 0, 'BindingErrorCount': 0,
              'ControlCount': {k: counts[k] for k in order if counts[k]}})      # an object, never a string
header = rjson('Header.json')
header['LastSavedDateTimeUTC'] = datetime.datetime.now(datetime.timezone.utc).strftime('%m/%d/%Y %H:%M:%S')
ds = rjson('References\\DataSources.json')
ds['DataSources'] = [d for d in ds['DataSources'] if d.get('Type') == 'StaticDataSourceInfo']   # no real data sources
publish = rjson('Resources\\PublishInfo.json'); publish['AppName'] = a.name
hx = a.brand.lstrip('#'); publish['BackgroundColor'] = f'RGBA({int(hx[0:2],16)},{int(hx[2:4],16)},{int(hx[4:6],16)},1)'
sarif = rjson('AppCheckerResult.sarif')
for run in sarif.get('runs', []): run['results'] = []
modern = {'Themes': [{'EntityName': 'PowerAppsTheme', 'ThemeName': 'PowerAppsTheme'},
                     {'EntityName': theme, 'ThemeName': theme, 'BasePaletteColor': a.brand, 'HueTorsion': 0, 'Vibrancy': 0,
                      'ThemePrimaryColorLocked': True, 'Font': a.font}]}

def jdump(o, crlf=False):
    s = json.dumps(o, ensure_ascii=False, indent=2)
    return (s.replace('\n', '\r\n') if crlf else s).encode('utf-8')
def compact(o): return json.dumps(o, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
SRC_HEADER = ref.read('Src\\_EditorState.pa.yaml').decode('utf-8-sig').split('EditorState:')[0]
def src(fn): return (SRC_HEADER + open(os.path.join(a.ydir, fn), encoding='utf-8').read()).encode('utf-8')

entries = [('Header.json', compact(header)), ('Properties.json', jdump(props))]
for u, (s, fn) in controls.items():
    entries += [(f'Controls\\{u}.json', jdump({'TopParent': s}, crlf=True)), (f'Src\\{s["Name"]}.pa.yaml', src(fn))]
entries += [
    ('Controls\\1.json', jdump({'TopParent': app}, crlf=True)),
    ('Src\\App.pa.yaml', src('App.pa.yaml')),
    ('Src\\_EditorState.pa.yaml', (SRC_HEADER + yaml.dump({'EditorState': {'ScreensOrder': [s[0] for s in screens]}}, sort_keys=False)).encode('utf-8')),
    ('References\\Themes.json', ref.read('References\\Themes.json')),
    ('References\\DataSources.json', jdump(ds)),
    ('References\\ModernThemes.json', jdump(modern)),
    ('References\\Resources.json', ref.read('References\\Resources.json')),
    ('References\\Templates.json', jdump({**rjson('References\\Templates.json'), 'UsedTemplates': list(used_templates.values())})),
    ('AppCheckerResult.sarif', compact(sarif)),
    ('Resources\\PublishInfo.json', compact(publish)),
]
buf = io.BytesIO()
now = datetime.datetime.now().timetuple()[:6]
with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
    for n, data in entries:
        zi = zipfile.ZipInfo(n, date_time=now); zi.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(zi, data)
# Make it look like a Studio-written zip: Windows "made by", zero external attributes
b = bytearray(buf.getvalue())
eocd = b.rfind(b'PK\x05\x06'); n = struct.unpack_from('<H', b, eocd + 10)[0]; off = struct.unpack_from('<I', b, eocd + 16)[0]
for _ in range(n):
    struct.pack_into('<H', b, off + 4, 20); struct.pack_into('<I', b, off + 38, 0)
    fnl, exl, cml = struct.unpack_from('<HHH', b, off + 28); off += 46 + fnl + exl + cml
open(a.out, 'wb').write(b)
print('screens', [s[0] for s in screens])
print('controls', dict(counts))
print('warnings', len(warnings)); [print('  ' + x) for x in warnings]
print('written', a.out, len(b), 'bytes')
