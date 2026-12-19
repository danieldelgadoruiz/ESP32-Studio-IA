# ESP32 Studio IA

Aplicación de escritorio (Streamlit) que convierte una idea en un proyecto de electrónica
embebida completo: **placa + guía de carga, lista de componentes, esquemático de conexiones,
librerías y firmware Arduino listo para compilar.**

Escribes algo como:

> *"Quiero hacer un carrito y controlarlo por el celular"*

Y obtienes, en 20-60 segundos:

| # | Entrega | Qué incluye |
|---|---------|-------------|
| 1 | **Placa y guía de carga** | Placa recomendada con justificación de precio (ESP32 vs Arduino), alternativas, URL del gestor de placas, driver USB, pasos numerados y solución de problemas |
| 2 | **Componentes** | Lista separada en *electrónica de potencia*, *componentes físicos* y *fuente de poder* (+ cableado), con especificación, precio y término de búsqueda |
| 3 | **Esquemático** | Diagrama SVG de todas las conexiones, con buses de alimentación, leyenda por tipo de señal y tabla de cableado |
| 4 | **Librerías** | Nombre exacto, autor, versión y el texto que hay que escribir en el Library Manager |
| 5 | **Código** | Sketch `.ino` completo con servidor web, interfaz táctil embebida, PWM, watchdog de seguridad y comentarios en español |

---

## Instalación

### Opción rápida (Windows)

Doble clic en **`run.bat`** → se abre la app en el navegador.
La primera vez crea el entorno virtual e instala las dependencias (3-5 min).

> **`run.bat`** = usar la aplicación.  **`build_exe.bat`** = compilar el `.exe`.
> Si solo quieres generar proyectos, usa `run.bat`.

#### Si Windows dice que no encuentra Python

Muchas instalaciones dejan Python accesible solo mediante el lanzador `py`,
no con el comando `python`. El script ya prueba `py -3`, `python` y `python3`
en ese orden, pero si aun así falla:

1. Abre **Símbolo del sistema** en la carpeta del proyecto (escribe `cmd` en la
   barra de direcciones del Explorador y pulsa Enter).
2. Comprueba qué tienes: `py --version`
3. Lanza la app con: `py run.bat`

Si `py` tampoco existe, reinstala Python desde <https://www.python.org/downloads/windows/>
marcando la casilla **"Add python.exe to PATH"** en la primera pantalla.

#### Si aparece "El sistema no puede encontrar la ruta especificada"

Los `.bat` deben tener saltos de línea de Windows (CRLF). Si editaste o
descargaste los archivos con otra herramienta y se guardaron con saltos LF,
cmd.exe los interpreta mal. Vuelve a copiar los `.bat` originales del proyecto,
o ejecútalos desde el Símbolo del sistema con `run.bat`.

### Manual

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
streamlit run app.py
```

Se abre en `http://localhost:8501`.

### Requisitos

- Python 3.10 o superior
- Una API key **gratuita** de Gemini: <https://aistudio.google.com/apikey>

---

## Uso

1. Pega la API key en la barra lateral (se queda solo en memoria, no se guarda en disco).
2. Pulsa **Probar** para confirmar que la clave funciona.
3. Escribe tu idea y pulsa **Diseñar proyecto completo**.
4. Revisa las 7 pestañas y descarga el ZIP con todo el proyecto.

### Modo demo (sin API key)

Activa **Modo demo** en la barra lateral para cargar un proyecto de ejemplo completo
(carrito ESP32 con 17 componentes y firmware funcional). También puedes abrir la app
directamente con el ejemplo cargado:

```
http://localhost:8501/?demo=1
```

---

## Ajustes que cambian el resultado

| Ajuste | Efecto |
|--------|--------|
| **Placa preferida** | *Auto* deja que la IA elija por precio/capacidad; puedes forzar ESP32, S3, C3 o Arduino |
| **Nivel** | Cambia el tono de las explicaciones |
| **Presupuesto** | Empuja hacia componentes más baratos o mejores |
| **Restricciones extra** | "ya tengo un L298N", "sin soldadura", "carcasa impresa en 3D"… |

---

## Cómo está hecho

```
esp32-studio/
├── app.py                 # Interfaz Streamlit (7 pestañas)
├── launcher.py            # Lanzador para el .exe de PyInstaller
├── core/
│   ├── schemas.py         # Modelos Pydantic = esquema JSON que devuelve Gemini
│   ├── prompts.py         # Reglas de ingeniería (placas, pines, drivers, firmware)
│   ├── gemini.py          # Cliente Gemini: 2 fases, reintentos, errores en español
│   ├── schematic.py       # Generador de SVG (buses, curvas, leyenda)
│   ├── exporter.py        # ZIP, BOM CSV, README del proyecto
│   └── demo.py            # Proyecto de ejemplo
├── .streamlit/config.toml # Tema y ajustes del servidor
├── run.bat                # Ejecutar en Windows
├── build_exe.bat          # Compilar a .exe
└── requirements.txt
```

> Nota técnica: el esquemático se muestra con `st.image`, porque Streamlit
> elimina las etiquetas `<svg>` cuando se inyectan con `st.markdown` o `st.html`.
> `st.image` las renderiza como `<img>` y respeta la proporción del diagrama.

### Dos llamadas a Gemini, no una

1. **Fase 1 — arquitectura.** Devuelve un JSON estricto (`response_schema`): placa,
   componentes, conexiones, librerías y guía de carga.
2. **Fase 2 — firmware.** Recibe ese JSON ya validado y escribe el código respetando
   *exactamente* los pines del esquemático.

Separarlas evita el error clásico de que el código use pines distintos a los del diagrama,
y permite regenerar solo el firmware sin rehacer el diseño.

### Reglas de ingeniería que aplica el prompt

- Prefiere ESP32 (~USD 4-7) sobre Arduino UNO (~USD 12-25) porque trae WiFi y servidor web.
- Lógica a 3.3 V: avisa cuando un sensor entrega 5 V.
- Nunca alimenta motores desde el pin 5V/3V3: usa L298N, TB6612, MOSFET, relé o buck.
- Evita GPIO 6-11 (flash) y no usa 34-39 como salida.
- Calcula la fuente con margen sobre el consumo real (incluida la corriente de arranque).

---

## Compilar el ejecutable

```bat
build_exe.bat
```

Genera `dist\ESP32Studio\ESP32Studio.exe`. Para llevarlo a otro equipo hay que copiar
**toda la carpeta** `dist\ESP32Studio` (Streamlit necesita sus archivos de datos).

---

## Problemas frecuentes

| Síntoma | Causa / solución |
|---------|------------------|
| "El sistema no puede encontrar la ruta especificada" | Los `.bat` tienen saltos de línea LF. Copia los originales (deben ser CRLF) o ejecuta `run.bat` desde el Símbolo del sistema |
| Dice que no hay Python pero sí está instalado | No está en el PATH. Usa `py run.bat`; si `py` no existe, reinstala marcando "Add python.exe to PATH" |
| "Gemini rechazó la API key" | Clave incompleta o desactivada. Cópiala de nuevo, sin espacios |
| "Se agotó la cuota" | Límite gratuito por minuto. Espera 1-2 min o usa `gemini-2.5-flash-lite` |
| "La respuesta quedó truncada" | Proyecto demasiado grande: reduce el alcance o usa `gemini-2.5-pro` |
| La app abre en blanco | Otro proceso ocupa el puerto 8501: `streamlit run app.py --server.port 8502` |
| El esquemático no se ve | Descarga el SVG desde la misma pestaña y ábrelo en el navegador |

---

## Aviso

Los precios, especificaciones y conexiones los genera un modelo de lenguaje: **verifica
voltajes y corrientes con multímetro antes de energizar**. Trabaja siempre con la fuente
desconectada mientras cableas.
