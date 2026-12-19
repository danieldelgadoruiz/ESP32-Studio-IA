"""
ESP32 Studio IA — generador de proyectos de electrónica embebida.

Escribe una idea ("quiero un carrito que maneje con el celular") y la app
devuelve: placa recomendada + guía de carga, lista de componentes separada en
potencia / físicos / fuente, esquemático de conexiones, librerías y firmware
Arduino listo para compilar.
"""

from __future__ import annotations

import time
from datetime import datetime

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from core import gemini
from core.demo import DEMO_FIRMWARE, DEMO_PLAN
from core.exporter import bom_csv, build_zip, total_cost, wiring_csv
from core.schemas import CATEGORY_ICON, CATEGORY_ORDER, ProjectPlan
from core.schematic import build_schematic_svg, gpio_usage, mermaid_source, wiring_rows

# --------------------------------------------------------------------------- #
# Configuración de página
# --------------------------------------------------------------------------- #
st.set_page_config(
    page_title="ESP32 Studio IA",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

CSS = """
<style>
  .block-container {padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1240px;}
  #MainMenu, footer {visibility: hidden;}

  .hero {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 55%, #0e7490 100%);
    border-radius: 20px; padding: 30px 34px; margin-bottom: 22px; color: #f8fafc;
    position: relative; overflow: hidden;
  }
  .hero:after {
    content: ""; position: absolute; right: -60px; top: -60px; width: 240px; height: 240px;
    background: radial-gradient(circle, rgba(56,189,248,.35), transparent 65%);
  }
  .hero-badge {
    display: inline-block; font-size: 11px; letter-spacing: 2px; text-transform: uppercase;
    color: #67e8f9; border: 1px solid rgba(103,232,249,.35); border-radius: 999px;
    padding: 4px 12px; margin-bottom: 14px;
  }
  .hero h1 {font-size: 2.15rem; margin: 0 0 8px; font-weight: 700; letter-spacing: -.02em; color:#fff;}
  .hero p {margin: 0; color: #cbd5e1; font-size: 1rem; max-width: 720px; line-height: 1.55;}

  .step-num {
    display:inline-flex; align-items:center; justify-content:center; width:26px; height:26px;
    border-radius:8px; background:#0f172a; color:#fff; font-size:13px; font-weight:700;
    margin-right:10px; flex:0 0 26px;
  }
  .muted {color:#64748b; font-size:.86rem;}
  .price {font-variant-numeric: tabular-nums;}
  div[data-testid="stMetricValue"] {font-size: 1.4rem;}
  .stTabs [data-baseweb="tab-list"] {gap: 4px;}
  .stTabs [data-baseweb="tab"] {padding: 8px 14px;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

DEFAULTS = {
    "plan": None,
    "firmware": None,
    "schematic": None,
    "history": [],
    "prompt": "",
    "model_options": gemini.MODELOS_SUGERIDOS,
    "error": None,
    "generated_at": None,
}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)

# Permite abrir la app ya cargada con el ejemplo: http://localhost:8501/?demo=1
if st.query_params.get("demo") == "1" and st.session_state.plan is None:
    st.session_state.plan = DEMO_PLAN
    st.session_state.firmware = DEMO_FIRMWARE
    st.session_state.schematic = build_schematic_svg(DEMO_PLAN)
    st.session_state.demo = True


# --------------------------------------------------------------------------- #
# Sidebar
# --------------------------------------------------------------------------- #
def sidebar() -> dict:
    with st.sidebar:
        st.markdown("#### ⚙️ Configuración")
        st.text_input(
            "API key de Gemini",
            key="api_key",
            type="password",
            placeholder="AIza...",
            help="Se usa solo en tu equipo y no se guarda en disco.",
        )
        st.caption("[Consigue una API key gratis →](https://aistudio.google.com/apikey)")

        col1, col2 = st.columns(2)
        if col1.button("Probar", width="stretch"):
            try:
                with st.spinner("Consultando…"):
                    txt = gemini.ping(st.session_state.api_key, st.session_state.get("model", "gemini-2.5-flash"))
                st.success(f"Conexión OK · «{txt[:30]}»")
            except gemini.GeminiError as exc:
                st.error(str(exc))

        if col2.button("Modelos", width="stretch"):
            try:
                with st.spinner("Listando…"):
                    found = gemini.list_models(st.session_state.api_key)
                if found:
                    st.session_state.model_options = found
                    st.success(f"{len(found)} modelos disponibles")
                else:
                    st.warning("No se encontraron modelos.")
            except gemini.GeminiError as exc:
                st.error(str(exc))

        st.selectbox("Modelo", st.session_state.model_options, key="model")
        st.divider()

        st.markdown("#### 🎯 Ajustes del proyecto")
        st.selectbox(
            "Placa preferida",
            [
                "Auto (recomienda la mejor relación precio/capacidad)",
                "ESP32 obligatorio",
                "ESP32-S3 (cámara / USB nativo)",
                "ESP32-C3 (mínimo costo)",
                "Arduino UNO / Nano (sin WiFi)",
            ],
            key="board_pref",
        )
        st.selectbox("Tu nivel", ["Principiante", "Intermedio", "Avanzado"], key="skill")
        st.selectbox(
            "Presupuesto",
            ["Sin límite definido", "Menos de USD 15", "USD 15 - 40", "USD 40 - 80", "Más de USD 80"],
            index=2,
            key="budget",
        )
        st.selectbox("Comentarios del código", ["Español", "English", "Português"], key="comments_lang")
        st.text_area(
            "Restricciones extra",
            key="constraints",
            height=80,
            placeholder="Ej: ya tengo un L298N, usar solo piezas impresas en 3D, sin soldadura…",
        )
        st.divider()
        st.toggle("Modo demo (sin API key)", key="demo", help="Carga un proyecto de ejemplo completo para ver el resultado.")
        st.caption("v1.0 · ESP32 Studio IA")

        if st.session_state.history:
            st.divider()
            st.markdown("#### 🕘 Generados en esta sesión")
            labels = [f"{h['nombre']} · {h['hora']}" for h in st.session_state.history]
            pick = st.selectbox("Recuperar", ["—"] + labels, label_visibility="collapsed")
            if pick != "—":
                idx = labels.index(pick)
                item = st.session_state.history[idx]
                if st.button("Cargar proyecto", width="stretch"):
                    st.session_state.plan = item["plan"]
                    st.session_state.firmware = item["firmware"]
                    st.session_state.schematic = item["schematic"]
                    st.session_state.generated_at = item["hora"]
                    st.rerun()

    return {
        "api_key": st.session_state.api_key,
        "model": st.session_state.model,
        "board_pref": st.session_state.board_pref,
        "skill": st.session_state.skill,
        "budget": st.session_state.budget,
        "comments_lang": st.session_state.comments_lang,
        "constraints": st.session_state.constraints,
        "demo": st.session_state.demo,
    }


# --------------------------------------------------------------------------- #
# Generación
# --------------------------------------------------------------------------- #
def generar(idea: str, cfg: dict) -> bool:
    if not idea.strip():
        st.error("Escribe primero qué proyecto quieres construir.")
        return False

    if cfg["demo"]:
        with st.status("Cargando proyecto de ejemplo…", expanded=True) as status:
            status.write("Modo demo: no se consume cuota de API.")
            time.sleep(0.3)
            plan, firmware = DEMO_PLAN, DEMO_FIRMWARE
            status.update(label="Proyecto de ejemplo cargado", state="complete", expanded=False)
    else:
        try:
            with st.status("Diseñando tu proyecto…", expanded=True) as status:
                status.write("**Fase 1 de 2** · Analizando la idea y eligiendo la placa más rentable…")
                plan = gemini.design_project(
                    cfg["api_key"],
                    cfg["model"],
                    idea,
                    board_preference=cfg["board_pref"],
                    budget=cfg["budget"],
                    skill=cfg["skill"],
                    constraints=cfg["constraints"],
                )
                status.write(f"✅ Placa: **{plan.board.name}** · {len(plan.components)} componentes · {len(plan.connections)} conexiones")
                status.write("**Fase 2 de 2** · Escribiendo el firmware Arduino…")
                firmware = gemini.generate_firmware(
                    cfg["api_key"], cfg["model"], plan, comments_language=cfg["comments_lang"]
                )
                status.write(f"✅ Firmware listo · {len(firmware.files)} archivo(s)")
                status.update(label="Proyecto generado", state="complete", expanded=False)
        except gemini.GeminiError as exc:
            st.error(str(exc))
            return False
        except Exception as exc:  # noqa: BLE001
            st.error(f"Ocurrió un error inesperado: {exc}")
            return False

    st.session_state.plan = plan
    st.session_state.firmware = firmware
    st.session_state.schematic = build_schematic_svg(plan)
    st.session_state.generated_at = datetime.now().strftime("%H:%M")
    st.session_state.history.insert(
        0,
        {
            "nombre": plan.project_name[:38],
            "hora": st.session_state.generated_at,
            "plan": plan,
            "firmware": firmware,
            "schematic": st.session_state.schematic,
        },
    )
    st.session_state.history = st.session_state.history[:6]
    return True


# --------------------------------------------------------------------------- #
# Vistas
# --------------------------------------------------------------------------- #
def tab_proyecto(plan: ProjectPlan) -> None:
    gpio, _ = gpio_usage(plan)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Placa", plan.board.name.split("(")[0].strip(), help=plan.board.mcu)
    c2.metric("Dificultad", plan.difficulty)
    c3.metric("Montaje", plan.estimated_time)
    c4.metric("Costo estimado", f"USD {total_cost(plan):.0f}", help="Costo aproximado de la lista de materiales")

    st.markdown(f"### {plan.project_name}")
    st.markdown(f"*{plan.one_liner}*")
    st.write(plan.summary)

    st.divider()
    left, right = st.columns([1.15, 1])

    with left:
        with st.container(border=True):
            st.markdown("#### 🧠 Por qué esta placa")
            st.markdown(f"**{plan.board.name}**  \n<span class='muted'>{plan.board.mcu}</span>", unsafe_allow_html=True)
            st.write(plan.board.why)
            st.markdown("**Lo que aporta al proyecto**")
            for f in plan.board.key_features:
                st.markdown(f"- {f}")
            st.markdown(f"**Precio de referencia:** {plan.board.price_range_usd}")

        with st.expander("🔀 Alternativas consideradas"):
            for alt in plan.board.alternatives:
                st.markdown(f"- {alt}")

    with right:
        with st.container(border=True):
            st.markdown("#### 🔋 Arquitectura de energía")
            st.markdown(f"**Topología**  \n{plan.power.topology}")
            a, b = st.columns(2)
            a.metric("Voltaje", plan.power.voltage)
            b.metric("Corriente", plan.power.current)
            st.markdown(f"**Fuente principal**  \n{plan.power.main_supply}")
            st.markdown(f"**Autonomía**  \n{plan.power.runtime_note}")
            st.markdown(f"**Distribución**  \n{plan.power.distribution}")

        with st.container(border=True):
            st.markdown("#### ⚠️ Seguridad")
            for n in plan.power.safety_notes:
                st.markdown(f"- {n}")

    if plan.warnings:
        st.warning("**Advertencias del diseño**\n\n" + "\n".join(f"- {w}" for w in plan.warnings))

    st.caption(f"Pines GPIO usados: {gpio} · Conexiones totales: {len(plan.connections)}")


def tab_componentes(plan: ProjectPlan) -> None:
    st.markdown("### Lista de materiales")
    st.caption("Marca la casilla al comprar cada pieza; el estado se mantiene mientras la app esté abierta.")

    for cat in CATEGORY_ORDER:
        items = [c for c in plan.components if c.category == cat]
        if not items:
            continue
        subtotal = sum(i.unit_price_usd * i.qty for i in items)
        st.markdown(f"#### {CATEGORY_ICON[cat]} {cat.value}  ·  `USD {subtotal:.2f}`")

        df = pd.DataFrame(
            [
                {
                    "Comprado": False,
                    "Componente": i.name + ("  · opcional" if i.optional else ""),
                    "Cant.": i.qty,
                    "Especificación": i.spec,
                    "USD": round(i.unit_price_usd, 2),
                    "Búsqueda": i.search_term,
                }
                for i in items
            ]
        )
        st.data_editor(
            df,
            key=f"bom_{cat.name}",
            hide_index=True,
            width="stretch",
            num_rows="fixed",
            column_config={
                "Comprado": st.column_config.CheckboxColumn("✔", width="small"),
                "Componente": st.column_config.TextColumn("Componente", width="medium"),
                "Cant.": st.column_config.NumberColumn("Cant.", width="small"),
                "Especificación": st.column_config.TextColumn("Especificación", width="medium"),
                "USD": st.column_config.NumberColumn("USD", format="$%.2f", width="small"),
                "Búsqueda": st.column_config.TextColumn("Buscar como", width="medium"),
            },
            disabled=["Componente", "Cant.", "Especificación", "USD", "Búsqueda"],
        )

    st.divider()
    a, b, c = st.columns([1, 1, 2])
    a.metric("Costo total estimado", f"USD {total_cost(plan):.2f}")
    b.metric("Ítems distintos", len(plan.components))
    with c:
        st.download_button(
            "⬇️ Descargar lista (CSV)",
            bom_csv(plan).encode("utf-8-sig"),
            file_name="lista_componentes.csv",
            mime="text/csv",
            width="stretch",
        )

    if plan.wiring_notes:
        with st.expander("🔧 Notas de cableado y montaje"):
            for n in plan.wiring_notes:
                st.markdown(f"- {n}")


def tab_esquematico(plan: ProjectPlan, sch) -> None:
    head, action = st.columns([3, 1])
    head.markdown("### Esquemático de conexiones")
    head.caption("Cada línea es un cable. Las líneas verticales agrupadas son los buses de alimentación y tierra.")

    if sch is not None:
        with action:
            st.download_button(
                "⬇️ Descargar SVG",
                sch.svg.encode("utf-8"),
                file_name="esquematico.svg",
                mime="image/svg+xml",
                width="stretch",
                help="Ábrelo en el navegador para verlo a tamaño completo.",
            )
        # st.image acepta el SVG como cadena y lo escala con la proporción
        # correcta (st.markdown lo borra y st.html tampoco lo conserva).
        try:
            st.image(sch.svg, width="stretch")
        except Exception:
            components.html(sch.html, height=sch.height, scrolling=False)

    st.markdown("#### Tabla de conexiones")
    st.dataframe(
        pd.DataFrame(wiring_rows(plan)),
        hide_index=True,
        width="stretch",
        column_config={
            "Origen": st.column_config.TextColumn("Origen", width="small"),
            "Pin del módulo": st.column_config.TextColumn("Módulo → pin", width="medium"),
            "Señal": st.column_config.TextColumn("Señal", width="small"),
            "Cable": st.column_config.TextColumn("Cable", width="small"),
            "Nota": st.column_config.TextColumn("Nota", width="large"),
        },
    )

    a, b = st.columns(2)
    with a:
        st.download_button(
            "⬇️ Conexiones (CSV)",
            wiring_csv(plan).encode("utf-8-sig"),
            file_name="conexiones.csv",
            mime="text/csv",
            width="stretch",
        )
    with b:
        with st.popover("🧜 Diagrama Mermaid", width="stretch"):
            st.code(mermaid_source(plan), language="mermaid")


def tab_librerias(plan: ProjectPlan) -> None:
    st.markdown("### Librerías necesarias")
    st.caption("Busca cada nombre en Arduino IDE → Herramientas → Administrar bibliotecas.")

    for lib in plan.libraries:
        with st.container(border=True):
            head, badge = st.columns([3, 1])
            head.markdown(f"**{lib.name}** · <span class='muted'>{lib.author} · v{lib.version}</span>", unsafe_allow_html=True)
            badge.markdown(
                f"<div style='text-align:right;font-size:.78rem;color:#0e7490;background:#ecfeff;"
                f"border-radius:999px;padding:4px 10px;'>{lib.install_method}</div>",
                unsafe_allow_html=True,
            )
            st.write(lib.purpose)
            cols = st.columns([2, 2])
            cols[0].markdown("<span class='muted'>Buscar en el gestor</span>", unsafe_allow_html=True)
            cols[0].code(lib.search_term, language=None)
            if lib.url:
                cols[1].markdown("<span class='muted'>Documentación</span>", unsafe_allow_html=True)
                cols[1].markdown(f"[{lib.url}]({lib.url})")

    if any("core" in l.install_method.lower() for l in plan.libraries):
        st.info(
            "Las librerías marcadas como **incluidas en el core** ya vienen con el paquete ESP32: "
            "no hay que instalarlas, solo aparecerán disponibles al seleccionar la placa."
        )


def tab_codigo(plan: ProjectPlan, firmware) -> None:
    if firmware is None:
        st.info("El firmware no se generó. Vuelve a ejecutar el diseño.")
        return

    head, action = st.columns([3, 1])
    head.markdown(f"### Firmware · `{firmware.main_file}`")
    head.caption("Copia el código en Arduino IDE o descarga el proyecto completo.")

    with action:
        if st.button(
            "🔄 Regenerar código",
            width="stretch",
            disabled=st.session_state.get("demo", False),
            help="Reescribe solo el firmware manteniendo el mismo esquemático y los mismos pines.",
        ):
            try:
                with st.spinner("Reescribiendo el firmware…"):
                    nuevo = gemini.generate_firmware(
                        st.session_state.api_key,
                        st.session_state.model,
                        plan,
                        comments_language=st.session_state.comments_lang,
                    )
                st.session_state.firmware = nuevo
                if st.session_state.history:
                    st.session_state.history[0]["firmware"] = nuevo
                st.toast("Firmware regenerado", icon="🔄")
                st.rerun()
            except gemini.GeminiError as exc:
                st.error(str(exc))

    if firmware.pin_defines:
        with st.expander("📍 Mapa de pines usado en el código", expanded=False):
            st.dataframe(
                pd.DataFrame([p.model_dump() for p in firmware.pin_defines]).rename(
                    columns={"define": "Macro", "pin": "Pin", "function": "Función"}
                ),
                hide_index=True,
                width="stretch",
            )

    names = [f.filename for f in firmware.files]
    tabs = st.tabs(names) if len(names) > 1 else [st.container()]
    for tab, f in zip(tabs, firmware.files):
        with tab:
            st.caption(f.description)
            st.code(f.content, language="cpp", line_numbers=True)
            st.download_button(
                f"⬇️ Descargar {f.filename}",
                f.content.encode("utf-8"),
                file_name=f.filename,
                mime="text/plain",
                key=f"dl_{f.filename}",
            )

    a, b = st.columns(2)
    with a:
        with st.container(border=True):
            st.markdown("#### 🧭 Cómo está organizado")
            for n in firmware.code_notes:
                st.markdown(f"- {n}")
    with b:
        with st.container(border=True):
            st.markdown("#### ✅ Pruebas del firmware")
            for i, n in enumerate(firmware.test_procedure, 1):
                st.markdown(f"{i}. {n}")

    if firmware.next_steps:
        with st.expander("🚀 Siguientes pasos"):
            for n in firmware.next_steps:
                st.markdown(f"- {n}")


def tab_carga(plan: ProjectPlan) -> None:
    f = plan.flash
    st.markdown("### Cargar el programa en la placa")

    with st.container(border=True):
        st.markdown("#### 1 · Preparar el entorno")
        c1, c2 = st.columns(2)
        c1.markdown("**URL del gestor de placas**")
        c1.code(f.board_manager_url, language=None)
        c2.markdown("**Paquete a instalar**")
        c2.code(f.board_manager_name, language=None)
        c3, c4 = st.columns(2)
        c3.markdown(f"**Placa en el IDE:** `{f.arduino_ide_board}`")
        c4.markdown(f"**FQBN (arduino-cli):** `{f.fqbn}`")
        st.markdown(
            f"**Configuración:** velocidad {f.upload_speed} · flash {f.flash_size} · "
            f"particiones {f.partition_scheme}"
        )
        st.info(f"**Driver USB:** {f.driver_notes}")

    st.markdown("#### 2 · Paso a paso")
    for i, step in enumerate(f.steps, 1):
        with st.container(border=True):
            st.markdown(
                f"<div style='display:flex;align-items:flex-start'>"
                f"<span class='step-num'>{i}</span>"
                f"<div><strong>{step.title}</strong><br>"
                f"<span class='muted'>{step.detail}</span></div></div>",
                unsafe_allow_html=True,
            )

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("#### 3 · Verificación")
            for i, t in enumerate(f.test_steps, 1):
                st.markdown(f"{i}. {t}")
    with c2:
        with st.container(border=True):
            st.markdown("#### 4 · Si algo falla")
            for item in f.troubleshooting:
                with st.expander(item.problem):
                    st.write(item.solution)


def tab_exportar(plan: ProjectPlan, firmware, sch) -> None:
    st.markdown("### Exportar el proyecto")
    st.write(
        "El paquete incluye el README con todo el proyecto, la lista de materiales, "
        "las conexiones, el esquemático en SVG y el firmware."
    )
    data = build_zip(plan, firmware, sch)
    st.download_button(
        "⬇️ Descargar proyecto completo (.zip)",
        data,
        file_name=f"{plan.project_name[:40].replace(' ', '_')}.zip",
        mime="application/zip",
        type="primary",
        width="stretch",
    )
    st.caption(f"{(len(data) / 1024):.0f} KB · {len(plan.components)} componentes · {len(plan.connections)} conexiones")

    with st.expander("Ver JSON del diseño"):
        st.code(plan.model_dump_json(indent=2), language="json")


# --------------------------------------------------------------------------- #
# Flujo principal
# --------------------------------------------------------------------------- #
def hero() -> None:
    st.markdown(
        """
        <div class="hero">
          <div class="hero-badge">ESP32 · Arduino IDE · Gemini</div>
          <h1>ESP32 Studio IA</h1>
          <p>Describe tu proyecto en una frase. Recibes la placa más rentable, la lista de
          componentes separada en potencia, físicos y fuente de poder, el esquemático de
          conexiones, las librerías y el firmware Arduino listo para compilar.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


EJEMPLOS = [
    "Quiero hacer un carrito y controlarlo por el celular",
    "Un invernadero que riegue solo cuando la tierra esté seca",
    "Una cerradura con tarjeta RFID que registre quién entra",
    "Un medidor de nivel de agua para el tanque de casa",
    "Una lámpara RGB controlada por WiFi desde el móvil",
]

cfg = sidebar()
hero()

col_input, col_side = st.columns([1.9, 1], gap="large")

with col_input:
    st.markdown("#### ¿Qué quieres construir?")
    idea = st.text_area(
        "Idea del proyecto",
        key="prompt",
        height=120,
        placeholder="Ej: Quiero hacer un carrito y controlarlo por el celular",
        label_visibility="collapsed",
    )
    st.caption("Cuanto más concreto, mejor sale el diseño: qué debe hacer, con qué se controla, dónde se usa.")

with col_side:
    st.markdown("#### Ideas rápidas")
    for ej in EJEMPLOS[:4]:
        if st.button(ej, width="stretch", key=f"ej_{ej[:14]}"):
            st.session_state.prompt = ej
            st.rerun()

go = st.button("🚀 Diseñar proyecto completo", type="primary", width="stretch")

if go:
    ok = generar(idea, cfg)
    if ok:
        st.toast("Proyecto generado", icon="✅")

plan = st.session_state.plan
if plan is None:
    st.info(
        "**Cómo funciona** · 1) Pega tu API key de Gemini (o activa el modo demo). "
        "2) Escribe la idea. 3) Pulsa *Diseñar proyecto completo*. "
        "En 20-60 segundos tendrás placa, componentes, esquemático, librerías y código."
    )
    st.stop()

firmware = st.session_state.firmware
sch = st.session_state.schematic or build_schematic_svg(plan)

st.divider()
t1, t2, t3, t4, t5, t6, t7 = st.tabs(
    ["🧠 Proyecto y placa", "🧩 Componentes", "🔌 Esquemático", "📚 Librerías", "💻 Código", "⚡ Carga", "📦 Exportar"]
)

with t1:
    tab_proyecto(plan)
with t2:
    tab_componentes(plan)
with t3:
    tab_esquematico(plan, sch)
with t4:
    tab_librerias(plan)
with t5:
    tab_codigo(plan, firmware)
with t6:
    tab_carga(plan)
with t7:
    tab_exportar(plan, firmware, sch)

st.divider()
st.caption(
    "Los precios y especificaciones son estimaciones generadas por IA: verifica el voltaje y la corriente "
    "de cada módulo antes de conectarlo. La IA puede equivocarse; el multímetro no."
)
