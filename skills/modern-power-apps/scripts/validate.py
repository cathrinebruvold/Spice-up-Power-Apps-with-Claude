#!/usr/bin/env python3
"""Check a folder of pa.yaml files before pasting, building or packing.

usage: python3 validate.py <yaml dir> [--strict]

Errors (exit code 1):
  - a file that does not parse as YAML, or has no top-level Screens:/App:
  - a single-line formula with ':' or '#' (PA1001): put it in a |- block
  - a property value that doesn't start with '='
  - a control name used twice in the app (screens included)
  - unbalanced (), [] or {} in a formula (text in double quotes is ignored)
  - a reference like conXBody.Width to a control that doesn't exist
Warnings (exit code 0, or 1 with --strict):
  - FillPortions/AlignInContainer/LayoutMin*/LayoutMax* on a control whose parent is not an AutoLayout container
  - a property that isn't known for that control type (assets/known_properties.json, from Studio-saved apps):
    usually a typo or an invented property
"""
import json, os, re, sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
KNOWN = os.path.join(HERE, '..', 'assets', 'known_properties.json')
TYPE_MAP = {'GroupContainer': 'groupContainer', 'Label': 'label', 'Rectangle': 'rectangle', 'ModernButton': 'modernButton',
            'ModernIcon': 'modernIcon', 'ModernTextInput': 'modernTextInput', 'ModernToggle': 'modernToggle',
            'ModernDropdown': 'modernDropdown', 'ModernCombobox': 'modernCombobox', 'Gallery': 'gallery',
            'HtmlViewer': 'htmlViewer', 'ModernText': 'modernText'}
LAYOUT_CHILD = {'FillPortions', 'AlignInContainer', 'LayoutMinWidth', 'LayoutMinHeight', 'LayoutMaxWidth', 'LayoutMaxHeight'}
PREFIXES = ('con', 'lbl', 'btn', 'ico', 'txt', 'drp', 'cmb', 'tgl', 'gal', 'rec', 'html', 'img', 'chk', 'frm', 'pdf')
REF = re.compile(r"(?<![\w.'\"])((?:%s)[A-Z]\w*)\." % '|'.join(PREFIXES))
SINGLE = re.compile(r'^\s*([\w#]+): (=.*)$')


def strip_strings(s):
    return re.sub(r'"(?:[^"]|"")*"', '""', s)


def balanced(s):
    s = strip_strings(s)
    s = re.sub(r'//[^\n]*', '', s)
    stack, pairs = [], {')': '(', ']': '[', '}': '{'}
    for ch in s:
        if ch in '([{':
            stack.append(ch)
        elif ch in ')]}':
            if not stack or stack.pop() != pairs[ch]:
                return False
    return not stack


def main():
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    strict = '--strict' in sys.argv
    if len(args) != 1 or not os.path.isdir(args[0]):
        print(__doc__)
        sys.exit(2)
    ydir = args[0]
    known = json.load(open(KNOWN, encoding='utf-8')) if os.path.exists(KNOWN) else {}
    errors, warnings, names, formulas = [], [], {}, []

    files = sorted(f for f in os.listdir(ydir) if f.endswith('.pa.yaml'))
    if not files:
        print(f'no *.pa.yaml files in {ydir}')
        sys.exit(1)

    def control_type(body):
        return str(body.get('Control', '')).split('@')[0]

    def walk(children, fn, parent_auto, path):
        for item in children or []:
            if not isinstance(item, dict) or len(item) != 1:
                errors.append(f'{fn}: Children under {path} must be a list of one-key maps')
                continue
            (name, body), = item.items()
            if name in names:
                errors.append(f'{fn}: control name {name} is also used in {names[name]}')
            names[name] = fn
            body = body or {}
            ctype = control_type(body)
            props = body.get('Properties') or {}
            tkey = TYPE_MAP.get(ctype)
            for k, v in props.items():
                v = '' if v is None else str(v)
                if not v.startswith('='):
                    errors.append(f'{fn}: {name}.{k} does not start with "=": {v[:60]}')
                formulas.append((fn, f'{name}.{k}', v))
                if k in LAYOUT_CHILD and not parent_auto:
                    warnings.append(f'{fn}: {name}.{k} only works inside an AutoLayout container (dropped by Studio)')
                elif tkey and tkey in known and k not in known[tkey] and k not in LAYOUT_CHILD:
                    warnings.append(f'{fn}: {name}.{k} is not a known {ctype} property')
            is_auto = ctype == 'GroupContainer' and body.get('Variant') == 'AutoLayout'
            walk(body.get('Children'), fn, is_auto, name)

    for fn in files:
        path = os.path.join(ydir, fn)
        for i, line in enumerate(open(path, encoding='utf-8'), 1):
            m = SINGLE.match(line)
            if m and (':' in m.group(2) or '#' in m.group(2)):
                errors.append(f'{fn}:{i} single-line formula contains ":" or "#", use a |- block: {line.strip()[:90]}')
        try:
            doc = yaml.safe_load(open(path, encoding='utf-8'))
        except yaml.YAMLError as e:
            errors.append(f'{fn}: YAML does not parse: {str(e).splitlines()[0]}')
            continue
        if not isinstance(doc, dict) or not ({'Screens', 'App'} & set(doc)):
            errors.append(f'{fn}: no top-level Screens: or App:')
            continue
        if 'App' in doc:
            for k, v in ((doc['App'] or {}).get('Properties') or {}).items():
                formulas.append((fn, f'App.{k}', '' if v is None else str(v)))
        for sname, sbody in (doc.get('Screens') or {}).items():
            if sname in names:
                errors.append(f'{fn}: screen name {sname} is also used in {names[sname]}')
            names[sname] = fn
            sbody = sbody or {}
            for k, v in (sbody.get('Properties') or {}).items():
                formulas.append((fn, f'{sname}.{k}', '' if v is None else str(v)))
            walk(sbody.get('Children'), fn, False, sname)

    for fn, where, v in formulas:
        if not balanced(v):
            errors.append(f'{fn}: {where} has unbalanced brackets')
        for ref in set(REF.findall(strip_strings(v))):
            if ref not in names:
                errors.append(f'{fn}: {where} refers to {ref}, which is not a control in this app')

    for w in warnings:
        print('warning:', w)
    for e in errors:
        print('ERROR:', e)
    n_ctl = len(names)
    print(f'{len(files)} files, {n_ctl} screens and controls: {len(errors)} errors, {len(warnings)} warnings')
    sys.exit(1 if errors or (strict and warnings) else 0)


if __name__ == '__main__':
    main()
