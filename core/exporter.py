"""Exportación del proyecto: BOM en CSV, README y paquete ZIP completo."""

from __future__ import annotations

import csv
import io
import re
import zipfile
from typing import Optional

from .schemas import CATEGORY_ORDER, FirmwarePlan, ProjectPlan
from .schematic import Schematic


def total_cost(plan: ProjectPlan) -> float:
    return sum(max(0.0, c.unit_price_usd) * max(1, c.qty) for c in plan.components)


def bom_csv(plan: ProjectPlan) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["Categoría", "Componente", "Cantidad", "Especificación", "Uso", "Precio USD", "Subtotal USD", "Búsqueda", "Opcional"]
    )
    for cat in CATEGORY_ORDER:
        for c in [x for x in plan.components if x.category == cat]:
            writer.writerow(
                [
                    cat.value,
                    c.name,
                    c.qty,
                    c.spec,
                    c.purpose,
                    f"{c.unit_price_usd:.2f}",
                    f"{c.unit_price_usd * c.qty:.2f}",
                    c.search_term,
                    "Sí" if c.optional else "No",
                ]
            )
    writer.writerow([])
    writer.writerow(["", "TOTAL ESTIMADO", "", "", "", "", f"{total_cost(plan):.2f}"])
    return buf.getvalue()


def wiring_csv(plan: ProjectPlan) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Origen", "Módulo", "Pin del módulo", "Señal", "Color de cable", "Nota"])
    for c in plan.connections:
        writer.writerow([c.board_pin, c.component, c.component_pin, c.signal.value, c.wire_color, c.note])
    return buf.getvalue()


def _md_table(headers, rows) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "/") for x in r) + " |")
    return "\n".join(out)


def readme_md(plan: ProjectPlan, firmware: Optional[FirmwarePlan] = None) -> str:
    lines = [
        f"# {plan.project_name}",
        "",
        f"> {plan.one_liner}",
        "",
        f"**Placa:** {plan.board.name} · **Dificultad:** {plan.difficulty} · **Tiempo estimado:** {plan.estimated_time}",
        f"**Costo aproximado de componentes:** USD {total_cost(plan):.2f}",
        "",
        "## Resumen",
        "",
        plan.summary,
        "",
        "## 1. Placa y por qué",
        "",
        f"**{plan.board.name}** — {plan.board.mcu}",
        "",
        plan.board.why,
        "",
        "Características clave:",
        *[f"- {f}" for f in plan.board.key_features],
        "",
        "Alternativas consideradas:",
        *[f"- {a}" for a in plan.board.alternatives],
        "",
        "### Cómo cargar el programa",
        "",
        f"1. Instala Arduino IDE 2.x y añade en *Preferencias → Additional boards manager URLs*: `{plan.flash.board_manager_url}`",
        f"2. En el Gestor de placas instala **{plan.flash.board_manager_name}**.",
        f"3. Selecciona la placa **{plan.flash.arduino_ide_board}**, velocidad {plan.flash.upload_speed}, flash {plan.flash.flash_size}, particiones {plan.flash.partition_scheme}.",
        f"4. Driver USB: {plan.flash.driver_notes}",
        "",
        *[f"{i}. **{s.title}** — {s.detail}" for i, s in enumerate(plan.flash.steps, start=5)],
        "",
        "## 2. Componentes",
        "",
    ]

    for cat in CATEGORY_ORDER:
        items = [c for c in plan.components if c.category == cat]
        if not items:
            continue
        lines += [f"### {cat.value}", ""]
        lines.append(
            _md_table(
                ["Componente", "Cant.", "Especificación", "Precio USD"],
                [[c.name, c.qty, c.spec, f"{c.unit_price_usd:.2f}"] for c in items],
            )
        )
        lines.append("")

    lines += ["## 3. Esquemático de conexiones", "", "Abre `esquematico.svg` para ver el diagrama completo.", ""]
    lines.append(
        _md_table(
            ["Origen", "Módulo", "Pin", "Señal", "Cable"],
            [[c.board_pin, c.component, c.component_pin, c.signal.value, c.wire_color] for c in plan.connections],
        )
    )
    lines += ["", "### Energía", "", plan.power.topology, ""]
    lines += [f"- {n}" for n in plan.power.safety_notes]
    lines += ["", "### Notas de cableado", "", *[f"- {n}" for n in plan.wiring_notes], ""]

    lines += ["## 4. Librerías", ""]
    lines.append(
        _md_table(
            ["Librería", "Buscar en Library Manager", "Autor", "Instalación"],
            [[l.name, l.search_term, l.author, l.install_method] for l in plan.libraries],
        )
    )

    if firmware:
        lines += ["", "## 5. Código", "", f"Archivo principal: `{firmware.main_file}`", ""]
        for f in firmware.files:
            lines.append(f"- `{f.filename}` — {f.description}")
        lines += ["", "### Pruebas", "", *[f"{i}. {s}" for i, s in enumerate(firmware.test_procedure, 1)]]
        lines += ["", "### Siguientes pasos", "", *[f"- {s}" for s in firmware.next_steps]]

    if plan.warnings:
        lines += ["", "## Advertencias", "", *[f"- ⚠️ {w}" for w in plan.warnings]]

    lines += ["", "---", "", "_Generado con ESP32 Studio IA._"]
    return "\n".join(lines)


def _safe(name: str) -> str:
    name = re.sub(r"[^\w\-. ]+", "", name or "").strip().replace(" ", "_")
    return name or "proyecto"


def build_zip(plan: ProjectPlan, firmware: Optional[FirmwarePlan], schematic: Optional[Schematic]) -> bytes:
    buf = io.BytesIO()
    root = _safe(plan.project_name)

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{root}/README.md", readme_md(plan, firmware))
        z.writestr(f"{root}/bom.csv", bom_csv(plan))
        z.writestr(f"{root}/conexiones.csv", wiring_csv(plan))
        z.writestr(f"{root}/plan.json", plan.model_dump_json(indent=2))
        if schematic:
            z.writestr(f"{root}/esquematico.svg", schematic.svg)
        if firmware:
            z.writestr(f"{root}/firmware.json", firmware.model_dump_json(indent=2))
            for f in firmware.files:
                fname = f.filename if "." in f.filename else f"{f.filename}.ino"
                z.writestr(f"{root}/firmware/{fname}", f.content)
    return buf.getvalue()
