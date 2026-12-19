"""Generador de esquemáticos SVG a partir de la lista de conexiones.

No usa ninguna librería gráfica: dibuja el SVG a mano para que el resultado
sea un archivo vectorial limpio, descargable y con el tema claro del panel.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

from .schemas import Connection, ProjectPlan, SignalType

# --------------------------------------------------------------------------- #
# Paleta
# --------------------------------------------------------------------------- #
SIGNAL_COLORS = {
    SignalType.POWER.value: "#dc2626",
    SignalType.GND.value: "#334155",
    SignalType.DIGITAL.value: "#2563eb",
    SignalType.PWM.value: "#7c3aed",
    SignalType.ANALOG.value: "#0891b2",
    SignalType.I2C.value: "#059669",
    SignalType.SPI.value: "#ea580c",
    SignalType.UART.value: "#db2777",
    SignalType.OTHER.value: "#64748b",
}

RAIL_SIGNALS = {SignalType.POWER.value, SignalType.GND.value}

INK = "#0f172a"
MUTED = "#64748b"
BORDER = "#dbe2ea"
PANEL = "#f8fafc"

BOARD_PIN_RE = re.compile(r"^(GPIO|IO|D)\s?\d+$", re.IGNORECASE)
BOARD_PIN_NAMES = {
    "3V3", "3.3V", "3V3.", "5V", "VIN", "GND", "GND1", "GND2", "GND3",
    "TX", "RX", "TX0", "RX0", "EN", "VCC", "VBUS", "AREF", "RST", "IO0",
}

# --------------------------------------------------------------------------- #
# Geometría
# --------------------------------------------------------------------------- #
PAD = 36
BOARD_X = PAD
BOARD_W = 250
PIN_X = BOARD_X + BOARD_W          # 294
COMP_PIN_X = 830
COMP_W = 320
WIDTH = COMP_PIN_X + COMP_W + PAD  # 1334

BOARD_Y0 = 104
BOARD_HEADER = 76
ROW = 26
CROW = 24
COMP_HEADER = 34
COMP_GAP = 22


@dataclass
class Schematic:
    svg: str
    width: int
    height: int

    @property
    def html(self) -> str:
        """Documento autónomo para mostrar el SVG dentro de un iframe.

        Streamlit elimina las etiquetas <svg> si se inyectan con st.markdown,
        así que el diagrama se muestra con components.html. El SVG escala al
        ancho del contenedor y la altura del iframe se pasa como la intrínseca,
        de modo que nunca se recorta.
        """
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<style>html,body{margin:0;padding:0;background:#ffffff;overflow:hidden;}"
            "svg{display:block;width:100%;height:auto;}</style></head><body>"
            f"{self.svg}</body></html>"
        )


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _esc(value: object) -> str:
    # U+2212 (menos tipográfico) no existe en todas las fuentes: se normaliza.
    return html.escape(str(value).replace("\u2212", "-"), quote=True)


def _clip(text: str, limit: int) -> str:
    text = (text or "").strip()
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _wrap(text: str, limit: int, max_lines: int = 2) -> List[str]:
    """Parte un título largo en varias líneas por palabras."""
    text = (text or "").strip()
    words = text.split()
    lines: List[str] = []
    current = ""
    for w in words:
        if not current:
            current = w
        elif len(current) + 1 + len(w) <= limit:
            current += " " + w
        else:
            lines.append(current)
            current = w
            if len(lines) == max_lines:
                break
    if current and len(lines) < max_lines:
        lines.append(current)
    if len(lines) == max_lines and len(" ".join(lines)) < len(text):
        lines[-1] = _clip(lines[-1] + " …", limit + 2)
    return lines or [""]


def _is_board_pin(name: str) -> bool:
    name = (name or "").strip()
    return bool(BOARD_PIN_RE.match(name)) or name.upper() in BOARD_PIN_NAMES


def _color(signal: SignalType) -> str:
    return SIGNAL_COLORS.get(signal.value, SIGNAL_COLORS[SignalType.OTHER.value])


# --------------------------------------------------------------------------- #
# Generador principal
# --------------------------------------------------------------------------- #
def build_schematic_svg(plan: ProjectPlan) -> Schematic:
    conns: List[Connection] = [
        c for c in plan.connections if (c.board_pin or "").strip() and (c.component or "").strip()
    ]
    if not conns:
        return _empty_svg(plan)

    # --- Orígenes (columna izquierda) -------------------------------------
    origins: List[str] = []
    for c in conns:
        if c.board_pin not in origins:
            origins.append(c.board_pin)
    board_nodes = [o for o in origins if _is_board_pin(o)]
    ext_nodes = [o for o in origins if not _is_board_pin(o)]

    # --- Destinos (columna derecha) ---------------------------------------
    comps: List[str] = []
    comp_pins: Dict[str, List[str]] = {}
    for c in conns:
        if c.component not in comp_pins:
            comps.append(c.component)
            comp_pins[c.component] = []
        if c.component_pin not in comp_pins[c.component]:
            comp_pins[c.component].append(c.component_pin)

    # --- Posiciones verticales -------------------------------------------
    origin_y: Dict[str, float] = {}

    y = BOARD_Y0 + BOARD_HEADER + 20
    for node in board_nodes:
        origin_y[node] = y
        y += ROW
    board_box_h = (y - BOARD_Y0) + 12
    board_bottom = BOARD_Y0 + board_box_h

    ext_y0 = board_bottom + 26
    ext_header = 40
    ext_box_h = 0
    if ext_nodes:
        y = ext_y0 + ext_header + 16
        for node in ext_nodes:
            origin_y[node] = y
            y += ROW
        ext_box_h = (y - ext_y0) + 12

    left_bottom = ext_y0 + ext_box_h if ext_nodes else board_bottom

    comp_y0 = BOARD_Y0
    comp_pin_y: Dict[Tuple[str, str], float] = {}
    comp_box: Dict[str, Tuple[float, float]] = {}
    cy = comp_y0
    for comp in comps:
        pins = comp_pins[comp]
        box_h = COMP_HEADER + len(pins) * CROW + 12
        comp_box[comp] = (cy, box_h)
        for i, pin in enumerate(pins):
            comp_pin_y[(comp, pin)] = cy + COMP_HEADER + 12 + i * CROW
        cy += box_h + COMP_GAP
    comps_bottom = cy - COMP_GAP

    height = int(max(left_bottom, comps_bottom) + 96)

    # --- Reparto de cables -----------------------------------------------
    rails: Dict[str, List[Connection]] = {}
    signals: List[Connection] = []
    for c in conns:
        if c.signal.value in RAIL_SIGNALS:
            rails.setdefault(c.board_pin, []).append(c)
        else:
            signals.append(c)

    rail_names = list(rails.keys())
    trunk_step = 30 if len(rail_names) <= 6 else max(14, 180 // max(1, len(rail_names)))

    body: List[str] = []

    # --- Pistas de alimentación (bus vertical) ---------------------------
    for idx, node in enumerate(rail_names):
        group = rails[node]
        color = _color(group[0].signal)
        tx = PIN_X + 46 + idx * trunk_step
        oy = origin_y[node]
        target_ys = [comp_pin_y[(c.component, c.component_pin)] for c in group]

        ys = [oy] + target_ys
        body.append(
            f'<path d="M {PIN_X + 4},{oy:.1f} H {tx}" stroke="{color}" stroke-width="2" fill="none" opacity="0.85"/>'
        )
        body.append(
            f'<line x1="{tx}" y1="{min(ys):.1f}" x2="{tx}" y2="{max(ys):.1f}" '
            f'stroke="{color}" stroke-width="2" opacity="0.85"/>'
        )
        for c, ty in zip(group, target_ys):
            body.append(
                f'<line x1="{tx}" y1="{ty:.1f}" x2="{COMP_PIN_X - 6}" y2="{ty:.1f}" '
                f'stroke="{color}" stroke-width="2" opacity="0.85"/>'
            )
            body.append(f'<circle cx="{tx}" cy="{ty:.1f}" r="3" fill="{color}"/>')
        body.append(f'<circle cx="{tx}" cy="{oy:.1f}" r="3" fill="{color}"/>')

    # --- Cables de señal (curvas de Bézier) ------------------------------
    for c in signals:
        color = _color(c.signal)
        y0 = origin_y[c.board_pin]
        y1 = comp_pin_y[(c.component, c.component_pin)]
        x0, x1 = PIN_X + 4, COMP_PIN_X - 6
        dx = (x1 - x0) * 0.45
        body.append(
            f'<path d="M {x0},{y0:.1f} C {x0 + dx:.1f},{y0:.1f} {x1 - dx:.1f},{y1:.1f} {x1},{y1:.1f}" '
            f'stroke="{color}" stroke-width="1.9" fill="none" opacity="0.9"/>'
        )
        body.append(f'<circle cx="{x0}" cy="{y0:.1f}" r="3" fill="{color}"/>')
        body.append(f'<circle cx="{x1}" cy="{y1:.1f}" r="3" fill="{color}"/>')

    # --- Caja de la placa -------------------------------------------------
    body.append(
        f'<rect x="{BOARD_X}" y="{BOARD_Y0}" width="{BOARD_W}" height="{board_box_h:.0f}" rx="14" '
        f'fill="{PANEL}" stroke="{BORDER}" stroke-width="1.5"/>'
    )
    body.append(
        f'<path d="M {BOARD_X},{BOARD_Y0 + BOARD_HEADER} H {BOARD_X + BOARD_W}" stroke="{BORDER}" stroke-width="1.2"/>'
    )
    body.append(
        f'<rect x="{BOARD_X}" y="{BOARD_Y0}" width="{BOARD_W}" height="{BOARD_HEADER}" rx="14" fill="#eef2ff"/>'
    )
    body.append(
        f'<rect x="{BOARD_X}" y="{BOARD_Y0 + BOARD_HEADER - 14}" width="{BOARD_W}" height="14" fill="#eef2ff"/>'
    )
    body.append(
        f'<text x="{BOARD_X + 16}" y="{BOARD_Y0 + 24}" font-size="9" font-weight="700" '
        f'fill="#4338ca" letter-spacing="1.3">PLACA PRINCIPAL</text>'
    )
    title_lines = _wrap(plan.board.name, 30, 2)
    for i, line in enumerate(title_lines):
        body.append(
            f'<text x="{BOARD_X + 16}" y="{BOARD_Y0 + 46 + i * 17}" font-size="12.5" font-weight="700" '
            f'fill="{INK}">{_esc(line)}</text>'
        )

    for node in board_nodes:
        ny = origin_y[node]
        color = _color(next(c.signal for c in conns if c.board_pin == node))
        body.append(
            f'<text x="{PIN_X - 14}" y="{ny + 4:.1f}" font-size="12" text-anchor="end" '
            f'fill="{INK}" font-family="ui-monospace, Consolas, monospace">{_esc(node)}</text>'
        )
        body.append(
            f'<rect x="{PIN_X - 9}" y="{ny - 4:.1f}" width="9" height="9" rx="2" '
            f'fill="#ffffff" stroke="{color}" stroke-width="2"/>'
        )

    # --- Caja de nodos externos ------------------------------------------
    if ext_nodes:
        body.append(
            f'<rect x="{BOARD_X}" y="{ext_y0}" width="{BOARD_W}" height="{ext_box_h:.0f}" rx="14" '
            f'fill="#fffbeb" stroke="#fde68a" stroke-width="1.5"/>'
        )
        body.append(
            f'<text x="{BOARD_X + 16}" y="{ext_y0 + 24}" font-size="9.5" font-weight="700" '
            f'fill="#b45309" letter-spacing="1.2">DISTRIBUCIÓN DE ENERGÍA</text>'
        )
        for node in ext_nodes:
            ny = origin_y[node]
            color = _color(next(c.signal for c in conns if c.board_pin == node))
            body.append(
                f'<text x="{PIN_X - 14}" y="{ny + 4:.1f}" font-size="11" text-anchor="end" '
                f'fill="#78350f" font-family="ui-monospace, Consolas, monospace">{_esc(_clip(node, 22))}</text>'
            )
            body.append(
                f'<rect x="{PIN_X - 9}" y="{ny - 4:.1f}" width="9" height="9" rx="2" '
                f'fill="#ffffff" stroke="{color}" stroke-width="2"/>'
            )

    # --- Cajas de componentes --------------------------------------------
    for comp in comps:
        y0, box_h = comp_box[comp]
        pins = comp_pins[comp]
        body.append(
            f'<rect x="{COMP_PIN_X}" y="{y0:.0f}" width="{COMP_W}" height="{box_h:.0f}" rx="12" '
            f'fill="{PANEL}" stroke="{BORDER}" stroke-width="1.5"/>'
        )
        body.append(
            f'<rect x="{COMP_PIN_X}" y="{y0:.0f}" width="{COMP_W}" height="{COMP_HEADER}" rx="12" fill="#ecfdf5"/>'
        )
        body.append(
            f'<rect x="{COMP_PIN_X}" y="{y0 + COMP_HEADER - 12:.0f}" width="{COMP_W}" height="12" fill="#ecfdf5"/>'
        )
        body.append(
            f'<text x="{COMP_PIN_X + 16}" y="{y0 + 22:.0f}" font-size="13" font-weight="700" '
            f'fill="#065f46">{_esc(_clip(comp, 30))}</text>'
        )
        body.append(
            f'<text x="{COMP_PIN_X + COMP_W - 14}" y="{y0 + 22:.0f}" font-size="9" text-anchor="end" '
            f'fill="#047857">{len(pins)} pines</text>'
        )
        for pin in pins:
            py = comp_pin_y[(comp, pin)]
            color = _color(next(c.signal for c in conns if c.component == comp and c.component_pin == pin))
            body.append(
                f'<rect x="{COMP_PIN_X - 1}" y="{py - 4:.1f}" width="9" height="9" rx="2" '
                f'fill="#ffffff" stroke="{color}" stroke-width="2"/>'
            )
            body.append(
                f'<text x="{COMP_PIN_X + 16}" y="{py + 4:.1f}" font-size="11" '
                f'fill="#334155" font-family="ui-monospace, Consolas, monospace">{_esc(pin)}</text>'
            )

    # --- Cabecera y leyenda ----------------------------------------------
    used_signals: List[SignalType] = []
    for c in conns:
        if c.signal not in used_signals:
            used_signals.append(c.signal)

    header = [
        f'<text x="{PAD}" y="30" font-size="9.5" font-weight="700" fill="{MUTED}" letter-spacing="1.6">'
        f"ESQUEMÁTICO DE CONEXIONES</text>",
        f'<text x="{PAD}" y="62" font-size="23" font-weight="700" fill="{INK}">{_esc(_clip(plan.project_name, 52))}</text>',
        f'<text x="{PAD}" y="84" font-size="11.5" fill="{MUTED}">'
        f'{_esc(plan.board.name)} · {len(conns)} conexiones · {len(comps)} módulos</text>',
    ]

    legend_y = height - 40
    legend = [
        f'<line x1="{PAD}" y1="{legend_y - 26}" x2="{WIDTH - PAD}" y2="{legend_y - 26}" '
        f'stroke="{BORDER}" stroke-width="1"/>',
        f'<text x="{PAD}" y="{legend_y - 8}" font-size="9" font-weight="700" fill="{MUTED}" '
        f'letter-spacing="1.2">LEYENDA</text>',
    ]
    lx = PAD + 68
    for sig in used_signals:
        color = _color(sig)
        label = _clip(sig.value, 16)
        legend.append(f'<line x1="{lx}" y1="{legend_y - 11}" x2="{lx + 18}" y2="{legend_y - 11}" stroke="{color}" stroke-width="2.6"/>')
        legend.append(f'<text x="{lx + 24}" y="{legend_y - 7}" font-size="9.5" fill="#334155">{_esc(label)}</text>')
        lx += 30 + len(label) * 6.2

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
        f'width="100%" style="max-width:{WIDTH}px;display:block;font-family:Inter,\'Segoe UI\',system-ui,sans-serif;">'
        f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>'
        + "".join(header)
        + "".join(body)
        + "".join(legend)
        + "</svg>"
    )
    return Schematic(svg=svg, width=WIDTH, height=height)


def _empty_svg(plan: ProjectPlan) -> Schematic:
    height = 220
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="100%" '
        f'style="display:block;font-family:Inter,\'Segoe UI\',system-ui,sans-serif;">'
        f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>'
        f'<text x="{PAD}" y="60" font-size="14" font-weight="700" fill="{INK}">Sin conexiones para dibujar</text>'
        f'<text x="{PAD}" y="88" font-size="12" fill="{MUTED}">Vuelve a generar el proyecto.</text>'
        "</svg>"
    )
    return Schematic(svg=svg, width=WIDTH, height=height)


# --------------------------------------------------------------------------- #
# Tablas y formatos auxiliares
# --------------------------------------------------------------------------- #
def wiring_rows(plan: ProjectPlan) -> List[dict]:
    rows = []
    for c in plan.connections:
        rows.append(
            {
                "Origen": c.board_pin,
                "Pin del módulo": f"{c.component} → {c.component_pin}",
                "Señal": c.signal.value,
                "Cable": c.wire_color,
                "Nota": c.note or "—",
            }
        )
    return rows


def mermaid_source(plan: ProjectPlan) -> str:
    ids: Dict[str, str] = {}

    def nid(name: str) -> str:
        if name not in ids:
            ids[name] = f"n{len(ids)}"
        return ids[name]

    lines = ["flowchart LR", f'  board["{plan.board.name}"]']
    for c in plan.connections:
        src = c.board_pin
        dst = c.component
        if src not in ids:
            lines.append(f'  {nid(src)}(["{src}"])')
        if dst not in ids:
            lines.append(f'  {nid(dst)}["{dst}"]')
        label = f"{c.component_pin} · {c.signal.value}".replace('"', "'")
        arrow = "==>" if c.signal.value in RAIL_SIGNALS else "-->"
        lines.append(f'  {nid(src)} {arrow}|"{label}"| {nid(dst)}')
    return "\n".join(lines)


def gpio_usage(plan: ProjectPlan) -> Tuple[int, int]:
    """(pines GPIO usados, pines de señal totales) para el panel de métricas."""
    used = {c.board_pin for c in plan.connections if _is_board_pin(c.board_pin)}
    gpio = {p for p in used if BOARD_PIN_RE.match(p or "")}
    return len(gpio), len(used)
