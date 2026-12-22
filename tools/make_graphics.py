#!/usr/bin/env python3
"""Generate the labelled surface diagrams (SVG) for every LaunchStep view.

Usage:  python tools/make_graphics.py        (writes docs/img/*.svg)

Layout model: a 10x10 board. Display row 0 is the TOP button row,
display rows 1..8 are grid rows 8..1 (top to bottom), display row 9 is
the bottom button row. Column 0 is the left button column, columns 1..8
the grid, column 9 the right button column.
"""

import os

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'img')

# ---------------------------------------------------------------- geometry
CELL = 112
GAP = 16
PITCH = CELL + GAP
ML = 36                   # left margin
TITLE_H = 96              # title + subtitle band
BOARD_W = ML * 2 + 10 * PITCH - GAP

# ------------------------------------------------------------------ colors
BG = '#1e1e22'
BOARD = '#2a2a2e'
TXT = '#f2f2f2'
DIMTXT = '#b8b8c0'
DARKTXT = '#141418'

OFF = '#3a3a40'          # unlit pad
AMBER = '#e09a3c'
AMBER_D = '#7a5a2e'
VIOLET = '#9a66e0'
VIOLET_D = '#55406e'
GREEN = '#4cae54'
GREEN_D = '#35603a'
BLUE = '#4a8fd9'
BLUE_D = '#35506e'
CYAN = '#3cb8bc'
CYAN_D = '#2e5f62'
RED = '#d95252'
RED_D = '#6e3434'
YELLOW = '#e0e04e'
OLIVE = '#8a8a40'
WHITE = '#ececec'
GRAY = '#5c5c66'
PINK = '#d965a8'
PINK_D = '#6e3a58'
ORANGE = '#e07a3c'
PURPLE = '#b05ad9'

NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def note_name(n):
    return '%s%d' % (NOTE_NAMES[n % 12], n // 12 - 2)


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


# ------------------------------------------------------------- svg helpers
def text_lines(cx, cy, lines, size, color, weight='normal'):
    if not lines:
        return ''
    lh = size + 3
    y0 = cy - lh * (len(lines) - 1) / 2
    out = ''
    for i, ln in enumerate(lines):
        out += ('<text x="%g" y="%g" font-size="%g" fill="%s" '
                'font-weight="%s" text-anchor="middle" '
                'dominant-baseline="middle">%s</text>\n'
                % (cx, y0 + i * lh, size, color, weight, esc(ln)))
    return out


def pad(x, y, lines, fill, tcol=TXT, size=15, w=CELL, h=CELL):
    s = ('<rect x="%g" y="%g" width="%g" height="%g" rx="12" fill="%s"/>\n'
         % (x, y, w, h, fill))
    return s + text_lines(x + w / 2, y + h / 2, lines, size, tcol)


def button(x, y, lines, fill, tcol=TXT, size=13):
    r = CELL / 2 - 4
    cx, cy = x + CELL / 2, y + CELL / 2
    s = ('<circle cx="%g" cy="%g" r="%g" fill="%s" '
         'stroke="#46464e" stroke-width="2"/>\n' % (cx, cy, r, fill))
    return s + text_lines(cx, cy, lines, size, tcol)


def section_label(y, text):
    """A horizontal rule with centred text, spanning the grid columns."""
    x1 = ML + 1 * PITCH
    x2 = ML + 9 * PITCH - GAP
    mid = (x1 + x2) / 2
    wpx = len(text) * 10 + 36
    s = ('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="%s" '
         'stroke-width="2"/>\n' % (x1, y, x2, y, DIMTXT))
    s += ('<rect x="%g" y="%g" width="%g" height="26" rx="6" fill="%s"/>\n'
          % (mid - wpx / 2, y - 13, wpx, BG))
    s += text_lines(mid, y + 1, [text], 16, TXT, 'bold')
    return s


def cell_xy(dcol, drow, board_top):
    return ML + dcol * PITCH, board_top + drow * PITCH


def render(filename, title, subtitle, grid, outer, sections, footer):
    """grid: dict (grid_row 1..8, col 1..8) -> (lines, fill, tcol, size)
       outer: dict ('top'|'bottom'|'left'|'right', idx 1..8) -> same
       sections: list of (display_row_boundary 1..8, text) - line ABOVE
                 that display row
       footer: list of lines"""
    board_top = TITLE_H + 24
    footer_h = 30 + 24 * len(footer) + 16
    H = board_top + 10 * PITCH - GAP + 28 + footer_h
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
         'viewBox="0 0 %d %d" font-family="Segoe UI, Arial, sans-serif">'
         % (BOARD_W, H, BOARD_W, H)]
    o.append('<rect width="%d" height="%d" fill="%s"/>' % (BOARD_W, H, BG))
    o.append(text_lines(BOARD_W / 2, 40, [title], 30, TXT, 'bold'))
    o.append(text_lines(BOARD_W / 2, 76, [subtitle], 17, DIMTXT))
    o.append('<rect x="%g" y="%g" width="%g" height="%g" rx="20" fill="%s"/>'
             % (ML - 18, board_top - 18, 10 * PITCH - GAP + 36,
                10 * PITCH - GAP + 36, BOARD))

    # top row: Setup at col 0, buttons 91..98 at cols 1..8
    x, y = cell_xy(0, 0, board_top)
    o.append(button(x, y, ['Setup', 'save /', '+Shift reset'], GRAY, TXT, 12))
    for i in range(1, 9):
        spec = outer.get(('top', i), (['—'], OFF, DIMTXT, 13))
        x, y = cell_xy(i, 0, board_top)
        o.append(button(x, y, spec[0], spec[1], spec[2], spec[3]))

    # grid rows: display rows 1..8 = grid rows 8..1
    for drow in range(1, 9):
        grow = 9 - drow
        for col in range(1, 9):
            spec = grid.get((grow, col), ([''], OFF, TXT, 15))
            x, y = cell_xy(col, drow, board_top)
            o.append(pad(x, y, spec[0], spec[1], spec[2], spec[3]))
        # left/right buttons beside this grid row
        for side, dcol in (('left', 0), ('right', 9)):
            spec = outer.get((side, grow), (['—'], OFF, DIMTXT, 13))
            x, y = cell_xy(dcol, drow, board_top)
            o.append(button(x, y, spec[0], spec[1], spec[2], spec[3]))

    # bottom row: buttons 1..8
    for i in range(1, 9):
        spec = outer.get(('bottom', i), (['—'], OFF, DIMTXT, 13))
        x, y = cell_xy(i, 9, board_top)
        o.append(button(x, y, spec[0], spec[1], spec[2], spec[3]))

    for boundary, txt in sections:
        ly = board_top + boundary * PITCH - GAP / 2
        o.append(section_label(ly, txt))

    fy = board_top + 10 * PITCH - GAP + 46
    for i, ln in enumerate(footer):
        o.append(text_lines(BOARD_W / 2, fy + i * 24, [ln], 15, DIMTXT))

    o.append('</svg>')
    path = os.path.join(OUT, filename)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(o))
    print('wrote', path)


# --------------------------------------------------- shared outer buttons
def outer_buttons(bank_up, bank_down, active_mode='session'):
    btn = {}
    btn[('top', 1)] = (['Play', '/ Stop'], GREEN, DARKTXT, 14)
    btn[('top', 2)] = (['Tempo', '-5'], GRAY, TXT, 13)
    btn[('top', 3)] = (['Tempo', '+5'], GRAY, TXT, 13)
    btn[('top', 4)] = (['Quantize', '8/16/32'], GRAY, TXT, 12)
    btn[('top', 5)] = (['SESSION'],
                       GREEN if active_mode == 'session' else GREEN_D,
                       DARKTXT if active_mode == 'session' else TXT, 12)
    btn[('top', 6)] = (['NOTE', 'tap: AT', '+Shift: setup'],
                       BLUE if active_mode == 'note' else BLUE_D,
                       DARKTXT if active_mode == 'note' else TXT, 11)
    btn[('top', 7)] = (['DEVICE'],
                       AMBER if active_mode == 'device' else AMBER_D,
                       DARKTXT if active_mode == 'device' else TXT, 12)
    btn[('top', 8)] = (['USER', '+ metronome'],
                       PINK if active_mode == 'user' else PINK_D,
                       DARKTXT if active_mode == 'user' else TXT, 11)

    btn[('left', 8)] = (['Shift'], GRAY, TXT, 13)
    btn[('left', 7)] = (['Swing', '+'], CYAN_D, TXT, 13)
    btn[('left', 6)] = (['Swing', '-'], CYAN_D, TXT, 13)
    btn[('left', 5)] = (['Delete', 'hold 0.6s:', 'clear lane'], RED_D, TXT, 11)
    btn[('left', 4)] = bank_up
    btn[('left', 3)] = bank_down
    btn[('left', 2)] = (['Double', 'paste pat.', '+Shift: copy'], CYAN_D, TXT, 11)
    btn[('left', 1)] = (['Record', 'Arm', 'capture'], RED_D, TXT, 12)

    track_bright = [AMBER, VIOLET, GREEN, BLUE]
    track_dim = [AMBER_D, VIOLET_D, GREEN_D, BLUE_D]
    for i in range(1, 5):
        btn[('bottom', i)] = (['Track %d' % i, 'hold:', 'settings'],
                              track_bright[i - 1], DARKTXT, 12)
        btn[('bottom', i + 4)] = (['Mute %d' % i], track_dim[i - 1], TXT, 13)
        btn[('right', i)] = (['Solo %d' % i], OLIVE, TXT, 13)

    fills = ['1/32', '1/16', '1/8', '1/4']
    for i, f in enumerate(fills):
        btn[('right', 5 + i)] = (['Fill', f], VIOLET_D, TXT, 13)
    return btn


SESSION_BANK = ((['Drum', 'bank UP', 'nudge +*'], GRAY, TXT, 12),
                (['Drum', 'bank DOWN', 'nudge -*'], GRAY, TXT, 12))
PLAIN_BANK = ((['Drum', 'bank UP'], GRAY, TXT, 12),
              (['Drum', 'bank DOWN'], GRAY, TXT, 12))
NOTE_BANK = ((['Octave', 'UP'], GRAY, TXT, 13),
             (['Octave', 'DOWN'], GRAY, TXT, 13))


# ------------------------------------------------------------ view builders
def view_session():
    grid = {}
    for step in range(32):
        grow = 8 - step // 8
        col = 1 + step % 8
        grid[(grow, col)] = (['%d' % (step + 1)], AMBER_D, TXT, 17)
    # example: a few active steps + playhead
    grid[(8, 1)] = (['1'], AMBER, DARKTXT, 17)
    grid[(8, 5)] = (['5'], AMBER, DARKTXT, 17)
    grid[(7, 3)] = (['11', 'playhead'], WHITE, DARKTXT, 13)
    # drum pads
    for p in range(16):
        grow = 1 + p // 4
        col = 1 + p % 4
        grid[(grow, col)] = ([note_name(36 + p)], CYAN_D, TXT, 15)
    grid[(1, 1)] = (['C1', 'shown lane'], AMBER, DARKTXT, 12)
    # velocity selector
    for lv in range(16):
        grow = 1 + lv // 4
        col = 5 + lv % 4
        grid[(grow, col)] = (['%d' % ((lv + 1) * 8 - 1)], GRAY, TXT, 15)
    grid[(4, 8)] = (['127', 'selected'], AMBER, DARKTXT, 12)
    sections = [(1, 'Step sequencer - 32 steps of the shown note lane'),
                (5, 'Drum pads (select lane + play)   |   Velocity selector')]
    footer = [
        'Tap a step = toggle it (entered with the selected velocity; red velocity grid = dynamic mode, hit strength is used).',
        'Drum pads play live and pick which note lane the steps show. Hold Shift while tapping = select silently.',
        '* Bank buttons nudge held steps instead. Tap the selected velocity again = dynamic mode (tap any level to leave it).',
    ]
    render('view-1-session.svg', 'Session - step sequencer',
           'The main view. One track selected, one note lane shown at a time.',
           grid, outer_buttons(*SESSION_BANK, active_mode='session'), sections, footer)


def view_hold_step():
    grid = {}
    for step in range(32):
        grow = 8 - step // 8
        col = 1 + step % 8
        grid[(grow, col)] = (['%d' % (step + 1)], AMBER_D, TXT, 17)
    grid[(7, 3)] = (['11', '(finger', 'held here)'], AMBER, DARKTXT, 12)
    for p in range(16):
        grow = 1 + p // 4
        col = 1 + p % 4
        fill = AMBER_D if p < 11 else OFF
        tcol = TXT if p < 11 else DIMTXT
        grid[(grow, col)] = (['%d/16' % (p + 1)], fill, tcol, 14)
    grid[(3, 4)] = (['12/16', 'current'], WHITE, DARKTXT, 12)
    for lv in range(16):
        grow = 1 + lv // 4
        col = 5 + lv % 4
        grid[(grow, col)] = (['%d' % ((lv + 1) * 8 - 1)], GRAY, TXT, 15)
    grid[(4, 7)] = (['119', "step's", 'velocity'], WHITE, DARKTXT, 11)
    bank = ((['Nudge', '+1 tick'], CYAN, DARKTXT, 12),
            (['Nudge', '-1 tick'], CYAN, DARKTXT, 12))
    sections = [(1, 'Hold a step (or several) >= 0.2 s ...'),
                (5, 'Probability of the held step(s)   |   Set their velocity')]
    footer = [
        'While holding: drum pads = probability scale (1/16 ... 16/16), velocity pads = set velocity (adds the note if missing),',
        'Bank UP/DOWN = nudge off the grid (-2 ... +3 clock ticks). Releasing after a hold changes nothing - safe for peeking.',
        'Only quick, unedited taps toggle steps.',
    ]
    render('view-2-hold-step.svg', 'Session - hold-step editing',
           'Hold step pad(s) ~0.2 s: the lower half becomes per-step editing.',
           grid, outer_buttons(*bank, active_mode='session'), sections, footer)


def view_track_overlay():
    grid = {}
    for step in range(32):
        grow = 8 - step // 8
        col = 1 + step % 8
        fill = AMBER if step < 16 else OFF
        tcol = DARKTXT if step < 16 else DIMTXT
        grid[(grow, col)] = (['%d' % (step + 1)], fill, tcol, 17)
    grid[(7, 8)] = (['16', 'last step'], WHITE, DARKTXT, 13)
    TEAL = '#2f8f80'
    pats = [('P1', WHITE, 'playing'), ('P2', GREEN, 'chained'),
            ('P3', TEAL, 'chained', '+edited'), ('P4', RED_D, 'out')]
    for i, spec in enumerate(pats):
        nm, fl = spec[0], spec[1]
        lines = [nm] + list(spec[2:])
        grid[(4, 1 + i)] = (lines, fl,
                            DARKTXT if fl in (WHITE, GREEN) else TXT, 12)
    for i, g in enumerate(['25%', '50%', '75%', '100%']):
        grid[(4, 5 + i)] = (['Gate', g], AMBER_D if g != '50%' else WHITE,
                            TXT if g != '50%' else DARKTXT, 13)
    for ch in range(16):
        grow = 2 if ch < 8 else 3
        col = 1 + ch % 8
        grid[(grow, col)] = (['Ch %d' % (ch + 1)],
                             WHITE if ch == 9 else GRAY,
                             DARKTXT if ch == 9 else TXT, 14)
    rates = ['1/32', '1/16T', '1/16', '1/8T', '1/8', '1/4T', '1/4', '1/2']
    for i, rt in enumerate(rates):
        grid[(1, 1 + i)] = ([rt], WHITE if rt == '1/16' else GRAY,
                            DARKTXT if rt == '1/16' else TXT, 14)
    sections = [(1, 'Pattern length - tap a step = new last step'),
                (5, 'Patterns: tap = view/edit, hold = chain   |   Gate length'),
                (6, 'MIDI channel 1-16 (Ch 9-16 upper row, Ch 1-8 lower)'),
                (8, 'Step rate')]
    footer = [
        'Pattern pads: white = playing now, green = chained, red = not chained; a blue tint marks the one you are editing.',
        'Everything here is per track (pattern length is per pattern) and saved to flash with Setup.',
    ]
    render('view-3-track-settings.svg', 'Session - track settings overlay',
           'Hold a track-select button ~0.2 s. Example: 16-step pattern, channel 10, 1/16 rate.',
           grid, outer_buttons(*PLAIN_BANK, active_mode='session'), sections, footer)


def view_note():
    grid = {}
    root = 0            # C
    minor = {0, 2, 3, 5, 7, 8, 10}
    for grow in range(1, 9):
        for col in range(1, 9):
            n = 36 + (grow - 1) * 5 + (col - 1)
            rel = (n - root) % 12
            if rel == 0:
                fill, tc = PURPLE, DARKTXT
            elif rel in minor:
                fill, tc = BLUE_D, TXT
            else:
                fill, tc = OFF, DIMTXT
            grid[(grow, col)] = ([note_name(n)], fill, tc, 15)
    sections = []
    footer = [
        'Chromatic layout: rows stacked in fourths (+5 semitones per row). Purple = root, blue = in the chosen scale.',
        'Scale mode (settings page) re-maps the pads to scale degrees only - no wrong notes. Octave UP/DOWN on the left.',
        'Plays on its own MIDI channel, velocity-sensitive, poly aftertouch while pressed (tap NOTE to toggle).',
        'Shown: root C, natural minor. Shift+NOTE opens the settings page; capture records from here when armed.',
    ]
    render('view-4-note.svg', 'Note mode - playing surface',
           'A free 8x8 instrument. It never changes what the sequencer shows.',
           grid, outer_buttons(*NOTE_BANK, active_mode='note'), sections, footer)


def view_note_setup():
    grid = {}
    # top row (grid row 8): transpose and chromatic/scale toggle
    grid[(8, 1)] = (['Transpose', '-1 st'], GRAY, TXT, 12)
    grid[(8, 2)] = (['Transpose', '+1 st'], GRAY, TXT, 12)
    # dim orange = chromatic (the default); bright = scale mode
    grid[(8, 8)] = (['Chromatic', '/ Scale', 'toggle'], '#8a5630', TXT, 12)
    # black keys (grid row 7) / white keys (grid row 6); blue = in the
    # current scale (C natural minor), dim = out of scale
    minor = {0, 2, 3, 5, 7, 8, 10}
    blacks = {2: ('C#', 1), 3: ('D#', 3), 5: ('F#', 6),
              6: ('G#', 8), 7: ('A#', 10)}
    for col, (nm, semi) in blacks.items():
        fill = BLUE_D if semi in minor else OFF
        grid[(7, col)] = ([nm], fill, TXT if semi in minor else DIMTXT, 15)
    whites = [('C', 0), ('D', 2), ('E', 4), ('F', 5),
              ('G', 7), ('A', 9), ('B', 11)]
    for i, (nm, semi) in enumerate(whites):
        fill = BLUE_D if semi in minor else OFF
        grid[(6, 1 + i)] = ([nm], fill, TXT if semi in minor else DIMTXT, 15)
    grid[(6, 1)] = (['C', 'root'], PURPLE, DARKTXT, 13)
    scales = [['Natural', 'Minor'], ['Major'], ['Dorian'], ['Phrygian'],
              ['Mixo-', 'lydian'], ['Melodic', 'Minor'], ['Harmonic', 'Minor'],
              ['BeBop', 'Dorian'], ['Blues'], ['Minor', 'Pent.'],
              ['Hungarian', 'Minor'], ['Ukrainian', 'Dorian'], ['Marva'],
              ['Todi'], ['Whole', 'Tone'], ['Hirajoshi']]
    for i, sc in enumerate(scales):
        grow = 5 if i < 8 else 4
        col = 1 + i % 8
        fill = YELLOW if i == 0 else BLUE_D
        grid[(grow, col)] = (sc, fill, DARKTXT if i == 0 else TXT, 12)
    for ch in range(16):
        grow = 2 if ch < 8 else 1
        col = 1 + ch % 8
        grid[(grow, col)] = (['Ch %d' % (ch + 1)],
                             YELLOW if ch == 0 else OLIVE,
                             DARKTXT if ch == 0 else TXT, 14)
    sections = [(2, 'Root note select + scale viewer (piano layout)'),
                (4, 'Scale select - 16 scales'),
                (7, 'MIDI channel for note mode (Ch 1-8, then 9-16)')]
    footer = [
        'Open with Shift+NOTE (a latched page - press again or tap NOTE to return). Everything here is saved to flash.',
        'Transpose: +/-12 semitones. Chromatic/Scale toggle: bright orange = scale mode (pads play scale degrees only).',
        'Shown: root C, Natural Minor, channel 1 selected.',
    ]
    render('view-5-note-settings.svg', 'Note mode - settings page',
           'Shift + NOTE. Root, scale, layout, transpose and MIDI channel.',
           grid, outer_buttons(*NOTE_BANK, active_mode='note'), sections, footer)


def view_device():
    grid = {}
    cols = [RED, AMBER, YELLOW, GREEN, CYAN, BLUE, PURPLE, PINK]
    pct = ['100%', '85%', '71%', '57%', '43%', '28%', '14%', '0%']
    for col in range(1, 9):
        for drow, p in enumerate(pct):
            grow = 8 - drow
            lit = drow >= 3 if col % 2 else drow >= 5   # example fills
            grid[(grow, col)] = ([p], cols[col - 1] if lit else OFF,
                                 DARKTXT if lit else DIMTXT, 14)
    sections = [(1, 'Eight gliding faders - CC 20 ... CC 27 on channel 16')]
    footer = [
        'Tap a row to set the target: bottom = 0 %, top = 100 % (eight evenly spaced anchors).',
        'The fader GLIDES to the target - hit velocity sets the speed (hard = snap, soft = slow sweep).',
        'Incoming CC 20-27 on channel 16 moves the columns too, so the host can drive the display.',
        'Shown: odd columns at 57 %, even columns at 28 % (example values).',
    ]
    render('view-6-device.svg', 'Device mode - CC faders',
           'Eight columns, one CC each. MIDI-learn them in your host.',
           grid, outer_buttons(*PLAIN_BANK, active_mode='device'), sections, footer)


def view_user():
    grid = {}
    for grow in range(1, 9):
        for col in range(1, 9):
            idx = grow * 10 + col
            grid[(grow, col)] = (['%d' % idx], PINK_D, TXT, 15)
    grid[(5, 3)] = (['53', 'lit by host'], GREEN, DARKTXT, 12)
    grid[(2, 6)] = (['26', 'lit by host'], BLUE, TXT, 12)
    sections = [(1, '64 assignable pads - note number = pad index, channel 16')]
    footer = [
        'Pads send note-on/off on channel 16 with hit velocity - MIDI-learn them to anything in Loopy Pro.',
        'LED feedback: the host sends note-on (ch 16, same note); velocity picks the colour from the 128-colour',
        'Launchpad palette (velocity 0 / note-off = dark). Pad states persist across mode switches.',
        'The USER button itself blinks the metronome while playing: white on the "1", pink on beats 2-4.',
    ]
    render('view-7-user.svg', 'User mode - assignable pads',
           'A blank canvas for the host. Nothing here touches the sequencer.',
           grid, outer_buttons(*PLAIN_BANK, active_mode='user'), sections, footer)


os.makedirs(OUT, exist_ok=True)
view_session()
view_hold_step()
view_track_overlay()
view_note()
view_note_setup()
view_device()
view_user()
print('done')
