#!/usr/bin/env python3
"""Example: a list screen with top bar, KPI tiles, filter chips and a table, generated with parts.py.

python3 make_demo.py <out dir>      then
python3 ../../../scripts/validate.py <out dir>
python3 ../../../scripts/build_new_app.py <out dir> "Requests demo.msapp" --name "Requests demo" --brand "#1F5FAD"
"""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'scripts'))
from lib import write_app, write_screen, LBL, N, B          # noqa: E402
from parts import (root, topbar, H, V, chip, stat_tile, header_cell, col, status_pill, row_divider,  # noqa: E402
                   row_open_button, empty_state, CARD, pad)
from lib import C                                            # noqa: E402

out = sys.argv[1] if len(sys.argv) > 1 else 'demo-yaml'

FORMULAS = '''// Brand and neutral colours (Ocean theme). Change them here and the whole app follows.
CustomColors = {
    Background: {Default: RGBA(246,248,251,1)},
    Semantic: {SurfaceDefault: RGBA(255,255,255,1), SurfaceTinted: RGBA(237,243,251,1)},
    Neutral: {White: RGBA(255,255,255,1), Slate50: RGBA(248,250,252,1), Slate100: RGBA(241,245,249,1),
        Slate200: RGBA(226,232,240,1), Slate300: RGBA(203,213,225,1), Slate400: RGBA(148,163,184,1),
        Slate500: RGBA(100,116,139,1), Slate600: RGBA(71,85,105,1), Slate700: RGBA(51,65,85,1),
        Slate900: RGBA(15,23,42,1)},
    Brand: {Primary: RGBA(31,95,173,1), Dark: RGBA(24,76,138,1), Darker: RGBA(18,58,107,1),
        Light: RGBA(198,216,239,1), Tint: RGBA(237,243,251,1), Accent: RGBA(232,115,90,1)}
};
// Status -> text, pill background and dot
StatusStyle = Table(
    {status: "All", text: RGBA(51,65,85,1), background: RGBA(241,245,249,1), dot: RGBA(148,163,184,1)},
    {status: "New", text: RGBA(30,64,175,1), background: RGBA(219,234,254,1), dot: RGBA(37,99,235,1)},
    {status: "Approved", text: RGBA(22,101,52,1), background: RGBA(220,252,231,1), dot: RGBA(22,163,74,1)},
    {status: "Rejected", text: RGBA(153,27,27,1), background: RGBA(254,226,226,1), dot: RGBA(220,38,38,1)}
);
Me = User();
Initials(name: Text): Text = Upper(Left(name, 1));
// Sample data (dummy): replace with the real list or table in Studio
Requests = Table(
    {id: 1, title: "New laptop", owner: "Kari", status: "New"},
    {id: 2, title: "Training budget", owner: "Ola", status: "Approved"},
    {id: 3, title: "Conference trip", owner: "Nina", status: "Rejected"}
);'''

write_app(os.path.join(out, 'App.pa.yaml'), FORMULAS, 'ScreenList')

p = 'L'
chips = H('conLChips', [chip(p, k, k, 'CountRows(Requests)' if k == 'All' else f'CountIf(Requests, status = "{k}")', 'locLStatus')
                        for k in ('All', 'New', 'Approved', 'Rejected')],
          FillPortions='0', Height='40', LayoutGap='8', **pad(5))
tiles = H('conLTiles', [stat_tile(p, 'Open', 'Open', 'CountIf(Requests, status = "New")', f'{B}.Primary'),
                        stat_tile(p, 'Done', 'Approved', 'CountIf(Requests, status = "Approved")',
                                  'CustomColors.Brand.Dark', '"This year"')],
          FillPortions='0', Height='96', LayoutGap='12')
items = 'Filter(Requests, locLStatus = "All" || IsBlank(locLStatus) || status = locLStatus)'
header = H('conLHead', [header_cell(p, 'Title', 'Request', 3, 200), header_cell(p, 'Owner', 'Owner', 1, 100),
                        header_cell(p, 'Status', 'Status', 1, 120)],
           Fill=f'{N}.Slate50', FillPortions='0', Height='40', PaddingLeft='24', PaddingRight='12', LayoutGap='12')
row = H('conLRow', [LBL('lblLRowTitle', 'ThisItem.title', 11, weight='Semibold', **col(3, 200)),
                    LBL('lblLRowOwner', 'ThisItem.owner', 10, f'{N}.Slate700', **col(1, 100)),
                    status_pill('conLRowStatus', 'ThisItem.status', cell_width=120)],
        X='0', Y='0', Width='Parent.TemplateWidth', Height='Parent.TemplateHeight - 1', PaddingLeft='24',
        PaddingRight='12', LayoutGap='12')
gallery = C('galLRequests', 'Gallery', [row, row_divider('recLRowLine'),
                                       row_open_button('btnLRowOpen', 'Notify(ThisItem.title)')],
            variant='Vertical', Items=items, TemplateSize='48', TemplatePadding='0', FillPortions='1',
            AlignInContainer='AlignInContainer.Stretch')
table = CARD('conLTable', 'Vertical', [header, gallery,
                                       empty_state('lblLEmpty', '"No requests match the filter"',
                                                   'UpdateContext({locLStatus: "All"})',
                                                   Visible='galLRequests.AllItemsCount = 0')],
             FillPortions='1', LayoutAlignItems='LayoutAlignItems.Stretch')
body = V('conLBody', [tiles, chips, table], FillPortions='1', **pad(20), LayoutGap='12')
write_screen(os.path.join(out, 'ScreenList.pa.yaml'), 'ScreenList', {'Fill': 'CustomColors.Background.Default'},
             [root(p, [topbar(p, 'Requests', 'Sample app built with parts.py'), body])])
print('written', out)
