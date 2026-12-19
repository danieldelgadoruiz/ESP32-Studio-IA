"""Modelos de datos del proyecto.

Estos modelos cumplen doble función:
  1. Son el contrato interno de la aplicación (tipado + validación con Pydantic).
  2. Se envían a Gemini como `response_schema`, de modo que el modelo queda
     obligado a devolver exactamente esta estructura en JSON.
"""

from __future__ import annotations

from enum import Enum
from typing import List

from pydantic import BaseModel, Field


# --------------------------------------------------------------------------- #
# Enumeraciones
# --------------------------------------------------------------------------- #
class SignalType(str, Enum):
    POWER = "Alimentación"
    GND = "Tierra (GND)"
    DIGITAL = "Digital"
    PWM = "PWM"
    ANALOG = "Analógico"
    I2C = "I2C"
    SPI = "SPI"
    UART = "UART"
    OTHER = "Otro"


class ComponentCategory(str, Enum):
    POWER = "Electrónica de potencia"
    PHYSICAL = "Componentes físicos"
    SUPPLY = "Fuente de poder"
    WIRING = "Cableado y consumibles"


CATEGORY_ORDER = [
    ComponentCategory.POWER,
    ComponentCategory.PHYSICAL,
    ComponentCategory.SUPPLY,
    ComponentCategory.WIRING,
]

CATEGORY_ICON = {
    ComponentCategory.POWER: "⚡",
    ComponentCategory.PHYSICAL: "🔧",
    ComponentCategory.SUPPLY: "🔋",
    ComponentCategory.WIRING: "🧵",
}


# --------------------------------------------------------------------------- #
# Bloque 1 — Placa y guía de carga
# --------------------------------------------------------------------------- #
class BoardChoice(BaseModel):
    name: str = Field(description="Nombre comercial exacto de la placa, ej: 'ESP32 DevKit V1 (ESP32-WROOM-32)'")
    mcu: str = Field(description="Microcontrolador y características clave, ej: 'ESP32-WROOM-32, dual core 240 MHz, WiFi + BLE'")
    why: str = Field(description="Explicación de por qué esta placa es la mejor opción calidad/precio para ESTE proyecto (2-4 frases)")
    price_range_usd: str = Field(description="Rango de precio aproximado en USD, ej: 'USD 4 - 7'")
    key_features: List[str] = Field(description="4-6 características relevantes para el proyecto (WiFi, GPIO libres, ADC, PWM, etc.)")
    alternatives: List[str] = Field(description="2-3 alternativas con su ventaja/desventaja y precio aproximado")


class FlashStep(BaseModel):
    title: str = Field(description="Título corto del paso, ej: 'Instala Arduino IDE 2.x'")
    detail: str = Field(description="Instrucción concreta y accionable, con nombres exactos de menús y botones")


class FlashGuide(BaseModel):
    board_manager_url: str = Field(description="URL del gestor de placas que debe pegarse en Preferencias de Arduino IDE")
    board_manager_name: str = Field(description="Nombre del paquete a instalar en el gestor de placas, ej: 'esp32 by Espressif Systems'")
    arduino_ide_board: str = Field(description="Placa exacta a seleccionar en Herramientas > Placa, ej: 'ESP32 Dev Module'")
    fqbn: str = Field(description="FQBN para arduino-cli, ej: 'esp32:esp32:esp32'")
    upload_speed: str = Field(description="Velocidad de carga recomendada, ej: '921600'")
    flash_size: str = Field(description="Tamaño de flash a seleccionar, ej: '4MB (32Mb)'")
    partition_scheme: str = Field(description="Esquema de particiones recomendado")
    driver_notes: str = Field(description="Driver USB necesario (CP210x / CH340 / nativo) y cómo verificarlo")
    steps: List[FlashStep] = Field(description="5-8 pasos ordenados desde cero hasta ver el programa funcionando")
    test_steps: List[str] = Field(description="3-5 comprobaciones para verificar que el hardware y el firmware funcionan")
    troubleshooting: List["Troubleshoot"] = Field(description="4-6 problemas típicos con su solución concreta")


class Troubleshoot(BaseModel):
    problem: str = Field(description="Síntoma observable, ej: 'No aparece el puerto COM'")
    solution: str = Field(description="Solución paso a paso")


# --------------------------------------------------------------------------- #
# Bloque 2 — Componentes y energía
# --------------------------------------------------------------------------- #
class Component(BaseModel):
    category: ComponentCategory = Field(description="Categoría del componente")
    name: str = Field(description="Nombre del componente, ej: 'Puente H L298N'")
    qty: int = Field(description="Cantidad necesaria (entero >= 1)")
    spec: str = Field(description="Especificación técnica concreta: voltaje, corriente, modelo, tamaño")
    purpose: str = Field(description="Para qué se usa en este proyecto (1 frase)")
    unit_price_usd: float = Field(description="Precio unitario aproximado en USD (número, sin símbolo). Usa 0 si es desconocido")
    search_term: str = Field(description="Término de búsqueda exacto para encontrar el producto en tiendas, ej: 'L298N módulo puente H'")
    optional: bool = Field(description="True si el proyecto funciona sin este componente")


class PowerDesign(BaseModel):
    topology: str = Field(description="Arquitectura de energía, ej: 'Pack 2S Li-ion 7.4 V -> L298N -> motores; 7.4 V -> buck 5 V -> ESP32'")
    main_supply: str = Field(description="Fuente principal recomendada con modelo concreto")
    voltage: str = Field(description="Voltaje del sistema, ej: '7.4 V'")
    current: str = Field(description="Corriente máxima estimada, ej: '3 A pico'")
    runtime_note: str = Field(description="Autonomía estimada o nota de consumo")
    distribution: str = Field(description="Cómo se distribuye la energía y dónde va la tierra común")
    safety_notes: List[str] = Field(description="3-5 advertencias de seguridad eléctrica concretas")


# --------------------------------------------------------------------------- #
# Bloque 3 — Conexiones y librerías
# --------------------------------------------------------------------------- #
class Connection(BaseModel):
    board_pin: str = Field(
        description=(
            "Pin de origen. Si es del ESP32 usa el nombre real: 'GPIO25', 'GPIO21', '3V3', 'GND', 'VIN', '5V'. "
            "Si el origen NO es la placa (ej: positivo de batería, salida de un buck), escribe el nodo: 'Batería +', 'Buck OUT+', 'L298N +5V'"
        )
    )
    component: str = Field(description="Nombre del componente destino, igual que en la lista de componentes")
    component_pin: str = Field(description="Pin real del componente destino, ej: 'IN1', 'VCC', 'SDA', 'OUT+'")
    signal: SignalType = Field(description="Tipo de señal que transporta el cable")
    wire_color: str = Field(description="Color de cable recomendado, ej: 'Rojo', 'Negro', 'Amarillo'")
    note: str = Field(description="Aclaración técnica breve; cadena vacía si no aplica")


class LibrarySpec(BaseModel):
    name: str = Field(description="Nombre exacto de la librería tal como aparece en el Library Manager")
    search_term: str = Field(description="Texto exacto a escribir en el buscador del Library Manager")
    author: str = Field(description="Autor o empresa que la publica, ej: 'Espressif Systems', 'Bodge Worshipper'")
    version: str = Field(description="Versión recomendada, ej: '3.0.7' o 'incluida en el core'")
    purpose: str = Field(description="Para qué la usa el firmware")
    install_method: str = Field(description="'Incluida en el core ESP32', 'Gestor de librerías' o 'ZIP desde GitHub'")
    url: str = Field(description="URL oficial de descarga o documentación; cadena vacía si es parte del core")


# --------------------------------------------------------------------------- #
# Plan completo (Fase 1)
# --------------------------------------------------------------------------- #
class ProjectPlan(BaseModel):
    project_name: str = Field(description="Nombre corto y descriptivo del proyecto")
    one_liner: str = Field(description="Una frase que resume qué hace el dispositivo")
    summary: str = Field(description="Resumen técnico del proyecto en 3-5 frases: qué hace, cómo funciona y qué decisiones se tomaron")
    difficulty: str = Field(description="'Principiante', 'Intermedio' o 'Avanzado'")
    estimated_time: str = Field(description="Tiempo estimado de montaje, ej: '4-6 horas'")
    board: BoardChoice
    power: PowerDesign
    components: List[Component] = Field(description="Lista COMPLETA de componentes, incluyendo cables y tornillería")
    connections: List[Connection] = Field(description="TODAS las conexiones eléctricas, incluyendo alimentación y tierras")
    libraries: List[LibrarySpec] = Field(description="Librerías necesarias. Incluye las del core ESP32 aunque no haya que instalarlas")
    flash: FlashGuide = Field(description="Guía completa para cargar el programa en la placa desde Arduino IDE")
    wiring_notes: List[str] = Field(description="3-6 consejos de cableado y buenas prácticas")
    warnings: List[str] = Field(description="2-5 advertencias importantes de seguridad o compatibilidad")


# --------------------------------------------------------------------------- #
# Firmware (Fase 2)
# --------------------------------------------------------------------------- #
class CodeFile(BaseModel):
    filename: str = Field(description="Nombre del archivo con extensión, ej: 'carrito_esp32.ino'")
    description: str = Field(description="Qué contiene este archivo (1 frase)")
    content: str = Field(description="Código fuente COMPLETO y compilable. Sin marcadores de posición ni TODOs")


class PinDefine(BaseModel):
    define: str = Field(description="Nombre del macro, ej: 'PIN_MOTOR_IZQ_ADELANTE'")
    pin: str = Field(description="Pin del ESP32 asignado, ej: 'GPIO25'")
    function: str = Field(description="Función en el firmware, ej: 'PWM de avance del motor izquierdo'")


class FirmwarePlan(BaseModel):
    main_file: str = Field(description="Archivo principal que se abre en Arduino IDE")
    files: List[CodeFile] = Field(description="Todos los archivos del proyecto, empezando por el principal")
    pin_defines: List[PinDefine] = Field(description="Mapa de pines usado en el código, coherente con el esquemático")
    code_notes: List[str] = Field(description="3-6 notas sobre cómo está organizado el código y qué modificar")
    test_procedure: List[str] = Field(description="4-6 pasos para probar el firmware paso a paso")
    next_steps: List[str] = Field(description="3-5 mejoras o ampliaciones sugeridas")


Troubleshoot.model_rebuild()
