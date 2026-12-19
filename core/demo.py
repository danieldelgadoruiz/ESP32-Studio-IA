"""Proyecto de ejemplo incluido en la app (modo demo, sin API key).

Sirve para dos cosas:
  · Que el usuario vea el resultado completo antes de gastar cuota de Gemini.
  · Que el generador de esquemáticos y los exportadores tengan un caso real.
"""

from __future__ import annotations

from .schemas import FirmwarePlan, ProjectPlan

_PLAN_DATA = {
    "project_name": "Carrito RC controlado por WiFi",
    "one_liner": "Carrito con 4 motores que se maneja desde el navegador del celular, sin aplicación instalada.",
    "summary": (
        "El ESP32 crea su propia red WiFi y sirve una página web con controles táctiles. "
        "El celular se conecta a esa red, abre la IP del ESP32 y maneja el carrito en tiempo real. "
        "Los cuatro motores TT se agrupan en dos canales del puente H L298N (izquierda y derecha), "
        "lo que permite avanzar, retroceder y girar sobre su eje. "
        "La energía viene de un pack 2S de 18650 (7.4 V) que alimenta directo al L298N y, a través de un "
        "convertidor buck, entrega 5 V estables al ESP32. Se eligió ESP32 en lugar de Arduino UNO porque "
        "integra WiFi y servidor web sin módulos extra y cuesta la mitad."
    ),
    "difficulty": "Principiante",
    "estimated_time": "4 - 6 horas",
    "board": {
        "name": "ESP32 DevKit V1 (ESP32-WROOM-32)",
        "mcu": "ESP32-WROOM-32 · dual core 240 MHz · WiFi 802.11 b/g/n + BLE · 4 MB flash",
        "why": (
            "Es la placa más rentable del mercado: cuesta entre USD 4 y 7, mientras que un Arduino UNO R3 "
            "ronda los USD 12-25 y aun así necesitaría un módulo WiFi (ESP-01 + adaptador) para hacer lo mismo. "
            "El ESP32 ya trae WiFi, servidor web, 25 GPIO utilizables y PWM por hardware (LEDC) para los cuatro "
            "canales de motor, así que el control por celular no requiere ningún componente adicional."
        ),
        "price_range_usd": "USD 4 - 7",
        "key_features": [
            "WiFi integrado: el propio carrito sirve la interfaz web, sin app ni nube",
            "PWM LEDC por hardware en cualquier GPIO (0-33) para regular velocidad",
            "25 GPIO utilizables, suficientes para 4 motores + sensores futuros",
            "Alimentación 5 V por VIN con regulador propio y bajo consumo en reposo",
            "ADC de 12 bits para añadir sensores de batería o de línea",
            "Se programa igual que un Arduino, desde el mismo IDE",
        ],
        "alternatives": [
            "Arduino UNO R3 (USD 12-25) + módulo ESP-01: más caro, cableado extra y solo 6 PWM; solo conviene si ya lo tienes.",
            "ESP32-C3 SuperMini (USD 3-5): más barato y pequeño, pero con menos GPIO (11) y un solo núcleo; válido si recortas motores.",
            "Raspberry Pi Pico W (USD 6-8): buen microcontrolador, pero el stack WiFi es más incómodo para servir HTML en vivo.",
        ],
    },
    "power": {
        "topology": "Pack 2S Li-ion 7.4 V → fusible 3 A → interruptor → L298N (motores) y → buck MP1584 a 5.0 V → VIN del ESP32",
        "main_supply": "2 × 18650 de 3000 mAh en serie con BMS 2S de 8 A",
        "voltage": "7.4 V nominal (8.4 V cargado)",
        "current": "3 A de pico (motores arrancando) · 0.4 A en consumo continuo",
        "runtime_note": "Con 3000 mAh reales: 45-70 minutos de uso continuo, 3-4 horas en uso intermitente.",
        "distribution": (
            "El positivo de la batería pasa por fusible y interruptor antes de repartirse: una rama va al "
            "borne +12V del L298N y otra al IN+ del buck. Todas las tierras (batería, L298N, buck y ESP32) "
            "se unen en un solo punto. El buck se ajusta a 5.0 V con el potenciómetro ANTES de conectarlo al ESP32."
        ),
        "safety_notes": [
            "Nunca alimentes los motores desde el pin 5V o 3V3 del ESP32: el regulador se destruye.",
            "Ajusta el buck a 5.0 V midiendo con multímetro antes de conectar el ESP32.",
            "Respeta la polaridad de las 18650: invertir una celda daña el BMS y la batería.",
            "Pon un fusible de 3 A en serie con el positivo de la batería.",
            "Retira el jumper de 5V del L298N cuando uses un buck externo para evitar dos reguladores en conflicto.",
        ],
    },
    "components": [
        {
            "category": "Electrónica de potencia",
            "name": "Módulo puente H L298N",
            "qty": 1,
            "spec": "Doble canal, 2 A por canal, 5-35 V, disipador integrado, entradas ENA/IN1/IN2 y ENB/IN3/IN4",
            "purpose": "Invierte el giro y regula la velocidad de los dos grupos de motores.",
            "unit_price_usd": 2.5,
            "search_term": "modulo puente H L298N",
            "optional": False,
        },
        {
            "category": "Electrónica de potencia",
            "name": "Condensador electrolítico 470 µF / 16 V",
            "qty": 1,
            "spec": "470 µF, 16 V, radial, paso 5 mm",
            "purpose": "Filtra los picos de corriente de los motores y evita reinicios del ESP32.",
            "unit_price_usd": 0.3,
            "search_term": "condensador electrolitico 470uF 16V",
            "optional": True,
        },
        {
            "category": "Componentes físicos",
            "name": "Chasis 4WD acrílico de 2 niveles",
            "qty": 1,
            "spec": "Acrílico 19 × 13 cm, dos placas, con orificios para 4 motorreductores TT",
            "purpose": "Estructura del carrito donde se montan motores, batería y electrónica.",
            "unit_price_usd": 6.0,
            "search_term": "chasis 4wd acrilico 2 pisos",
            "optional": False,
        },
        {
            "category": "Componentes físicos",
            "name": "Motorreductor TT 1:48 eje doble",
            "qty": 4,
            "spec": "DC 3-6 V, 200 rpm, 1:48, eje doble, 0.8 A en carga",
            "purpose": "Tracción de las cuatro ruedas.",
            "unit_price_usd": 1.2,
            "search_term": "motorreductor TT 1:48 eje doble",
            "optional": False,
        },
        {
            "category": "Componentes físicos",
            "name": "Rueda de goma 65 mm",
            "qty": 4,
            "spec": "65 × 26 mm con acople hexagonal para motor TT",
            "purpose": "Ruedas motrices con buen agarre.",
            "unit_price_usd": 0.9,
            "search_term": "rueda 65mm motor TT",
            "optional": False,
        },
        {
            "category": "Componentes físicos",
            "name": "Rueda loca universal",
            "qty": 2,
            "spec": "Rueda loca metálica de 20 mm con soporte",
            "purpose": "Apoyo delantero y trasero para que el chasis no arrastre.",
            "unit_price_usd": 0.6,
            "search_term": "rueda loca universal 20mm",
            "optional": False,
        },
        {
            "category": "Componentes físicos",
            "name": "Kit de tornillería M3",
            "qty": 1,
            "spec": "40 tornillos M3×8, tuercas, arandelas y separadores de nylon",
            "purpose": "Fijar motores, chasis y placas.",
            "unit_price_usd": 1.5,
            "search_term": "kit tornillos M3 separadores nylon",
            "optional": False,
        },
        {
            "category": "Fuente de poder",
            "name": "Portapilas 18650 × 2 en serie",
            "qty": 1,
            "spec": "2S, cables 20 AWG, con tapa",
            "purpose": "Soporte de las celdas de alimentación.",
            "unit_price_usd": 1.0,
            "search_term": "portapilas 18650 x2 serie",
            "optional": False,
        },
        {
            "category": "Fuente de poder",
            "name": "Batería 18650 3000 mAh",
            "qty": 2,
            "spec": "Li-ion 3.7 V, 3000 mAh, con protección, descarga 10 A",
            "purpose": "Energía del carrito.",
            "unit_price_usd": 3.0,
            "search_term": "bateria 18650 3000mAh protegida",
            "optional": False,
        },
        {
            "category": "Fuente de poder",
            "name": "Convertidor buck MP1584EN",
            "qty": 1,
            "spec": "Entrada 4.5-28 V, salida ajustable 0.8-20 V, 3 A, salida fijada a 5.0 V",
            "purpose": "Baja los 7.4 V de la batería a 5 V estables para el ESP32.",
            "unit_price_usd": 1.2,
            "search_term": "modulo buck MP1584EN 3A",
            "optional": False,
        },
        {
            "category": "Fuente de poder",
            "name": "Módulo BMS 2S 8 A",
            "qty": 1,
            "spec": "Protección 2S 7.4 V, 8 A, con balanceo y sobre-descarga",
            "purpose": "Protege las celdas contra cortocircuito y descarga profunda.",
            "unit_price_usd": 1.5,
            "search_term": "modulo proteccion BMS 2S 8A",
            "optional": False,
        },
        {
            "category": "Fuente de poder",
            "name": "Cargador 8.4 V 1 A",
            "qty": 1,
            "spec": "8.4 V, 1 A, plug DC 5.5 × 2.1 mm",
            "purpose": "Recargar el pack 2S.",
            "unit_price_usd": 4.0,
            "search_term": "cargador 8.4V 1A conector DC",
            "optional": False,
        },
        {
            "category": "Fuente de poder",
            "name": "Interruptor de palanca 10 A",
            "qty": 1,
            "spec": "SPST, 250 V / 10 A, con terminales",
            "purpose": "Encendido general del carrito.",
            "unit_price_usd": 0.5,
            "search_term": "interruptor palanca SPST 10A",
            "optional": False,
        },
        {
            "category": "Fuente de poder",
            "name": "Portafusible en línea + fusible 3 A",
            "qty": 1,
            "spec": "Portafusible 5 × 20 mm con fusible de 3 A",
            "purpose": "Protección contra cortocircuitos en la línea principal.",
            "unit_price_usd": 0.6,
            "search_term": "portafusible en linea 5x20 con fusible",
            "optional": False,
        },
        {
            "category": "Cableado y consumibles",
            "name": "Cables Dupont hembra-hembra 20 cm",
            "qty": 1,
            "spec": "Kit de 40 unidades, 20 cm, calibre 24 AWG",
            "purpose": "Conexión de señales entre ESP32 y L298N.",
            "unit_price_usd": 1.2,
            "search_term": "cables dupont hembra hembra 20cm 40p",
            "optional": False,
        },
        {
            "category": "Cableado y consumibles",
            "name": "Cable de silicona 20 AWG (rojo y negro)",
            "qty": 2,
            "spec": "1 m por color, flexible, 20 AWG",
            "purpose": "Alimentación de motores y batería (corriente alta).",
            "unit_price_usd": 1.0,
            "search_term": "cable silicona 20AWG rojo negro",
            "optional": False,
        },
        {
            "category": "Cableado y consumibles",
            "name": "Borne de tornillo 2 vías 5 mm",
            "qty": 2,
            "spec": "2 posiciones, paso 5 mm, 10 A",
            "purpose": "Reparto ordenado del positivo y la tierra.",
            "unit_price_usd": 0.5,
            "search_term": "borne tornillo 2 vias 5mm",
            "optional": True,
        },
    ],
    "connections": [
        {"board_pin": "Batería +", "component": "L298N", "component_pin": "+12V", "signal": "Alimentación", "wire_color": "Rojo", "note": "A través del fusible de 3 A y el interruptor"},
        {"board_pin": "Batería −", "component": "L298N", "component_pin": "GND", "signal": "Tierra (GND)", "wire_color": "Negro", "note": "Tierra de potencia"},
        {"board_pin": "Batería +", "component": "Buck MP1584", "component_pin": "IN+", "signal": "Alimentación", "wire_color": "Rojo", "note": "Después del interruptor"},
        {"board_pin": "Batería −", "component": "Buck MP1584", "component_pin": "IN-", "signal": "Tierra (GND)", "wire_color": "Negro", "note": ""},
        {"board_pin": "Buck OUT+", "component": "ESP32", "component_pin": "VIN", "signal": "Alimentación", "wire_color": "Naranja", "note": "Ajustar el buck a 5.0 V antes de conectar"},
        {"board_pin": "Buck OUT-", "component": "ESP32", "component_pin": "GND", "signal": "Tierra (GND)", "wire_color": "Negro", "note": ""},
        {"board_pin": "L298N GND", "component": "ESP32", "component_pin": "GND", "signal": "Tierra (GND)", "wire_color": "Negro", "note": "Tierra común: sin esto el control no funciona"},
        {"board_pin": "GPIO25", "component": "L298N", "component_pin": "IN1", "signal": "Digital", "wire_color": "Amarillo", "note": "Sentido del motor izquierdo"},
        {"board_pin": "GPIO26", "component": "L298N", "component_pin": "IN2", "signal": "Digital", "wire_color": "Verde", "note": "Sentido del motor izquierdo"},
        {"board_pin": "GPIO27", "component": "L298N", "component_pin": "IN3", "signal": "Digital", "wire_color": "Azul", "note": "Sentido del motor derecho"},
        {"board_pin": "GPIO14", "component": "L298N", "component_pin": "IN4", "signal": "Digital", "wire_color": "Blanco", "note": "Sentido del motor derecho"},
        {"board_pin": "GPIO32", "component": "L298N", "component_pin": "ENA", "signal": "PWM", "wire_color": "Violeta", "note": "Velocidad lado izquierdo; quitar el jumper ENA"},
        {"board_pin": "GPIO33", "component": "L298N", "component_pin": "ENB", "signal": "PWM", "wire_color": "Gris", "note": "Velocidad lado derecho; quitar el jumper ENB"},
        {"board_pin": "GPIO4", "component": "L298N", "component_pin": "GND", "signal": "Tierra (GND)", "wire_color": "Negro", "note": "Referencia de señal opcional si el cable es largo"},
    ],
    "libraries": [
        {
            "name": "WiFi",
            "search_term": "WiFi",
            "author": "Espressif Systems",
            "version": "incluida en el core",
            "purpose": "Conecta el ESP32 a la red o crea el punto de acceso propio.",
            "install_method": "Incluida en el core ESP32",
            "url": "https://docs.espressif.com/projects/arduino-esp32/en/latest/api/wifi.html",
        },
        {
            "name": "WebServer",
            "search_term": "WebServer",
            "author": "Espressif Systems",
            "version": "incluida en el core",
            "purpose": "Servidor HTTP que entrega la página de control y recibe los comandos.",
            "install_method": "Incluida en el core ESP32",
            "url": "https://docs.espressif.com/projects/arduino-esp32/en/latest/api/webserver.html",
        },
        {
            "name": "Arduino-ESP32 (core)",
            "search_term": "esp32",
            "author": "Espressif Systems",
            "version": "3.0.7",
            "purpose": "Soporte de la placa, PWM LEDC, WiFi y WebServer. Se instala desde el gestor de placas.",
            "install_method": "Gestor de librerías",
            "url": "https://espressif.github.io/arduino-esp32/package_esp32_index.json",
        },
    ],
    "wiring_notes": [
        "Une primero todas las tierras y verifica continuidad con el multímetro antes de energizar.",
        "Retira los jumpers ENA y ENB del L298N: si los dejas puestos, el PWM no tiene efecto.",
        "Los cables de motor van a OUT1/OUT2 (izquierda) y OUT3/OUT4 (derecha); si un lado gira al revés, intercambia esos dos cables.",
        "Suelda o usa borneras en las conexiones de potencia: los Dupont no aguantan 2 A.",
        "Fija la batería con velcro y aleja el pack de los disipadores del L298N.",
    ],
    "warnings": [
        "El ESP32 trabaja a 3.3 V: no inyectes 5 V en sus GPIO.",
        "No alimentes el carrito por USB mientras los motores están conectados a la batería.",
        "El L298N disipa calor: no lo cubras y no lo pegues al acrílico sin separadores.",
        "Verifica la polaridad de las 18650 antes de cerrar el portapilas.",
    ],
    "flash": {
        "board_manager_url": "https://espressif.github.io/arduino-esp32/package_esp32_index.json",
        "board_manager_name": "esp32 by Espressif Systems",
        "arduino_ide_board": "ESP32 Dev Module",
        "fqbn": "esp32:esp32:esp32",
        "upload_speed": "921600",
        "flash_size": "4MB (32Mb)",
        "partition_scheme": "Default 4MB with spiffs (1.2MB APP/1.5MB SPIFFS)",
        "driver_notes": (
            "La mayoría de los DevKit V1 usan chip CP2102 (driver CP210x de Silicon Labs); algunos clones "
            "traen CH340 (driver CH341SER). Si al conectar no aparece ningún puerto COM, instala el driver "
            "que corresponda al chip serigrafiado junto al conector USB."
        ),
        "steps": [
            {"title": "Instala Arduino IDE 2.x", "detail": "Descárgalo de arduino.cc/en/software e instálalo. Evita la versión web: no detecta los puertos serie del ESP32."},
            {"title": "Añade el gestor de placas ESP32", "detail": "Archivo → Preferencias → 'Additional boards manager URLs' y pega https://espressif.github.io/arduino-esp32/package_esp32_index.json"},
            {"title": "Instala el paquete esp32", "detail": "Herramientas → Placa → Gestor de placas, busca 'esp32' e instala 'esp32 by Espressif Systems' (versión 3.x). Tarda varios minutos."},
            {"title": "Instala el driver USB", "detail": "Conecta la placa y revisa el Administrador de dispositivos. Si hay un signo amarillo, instala CP210x o CH341SER según el chip de tu placa."},
            {"title": "Selecciona la placa y el puerto", "detail": "Herramientas → Placa → ESP32 Arduino → 'ESP32 Dev Module'. Luego Herramientas → Puerto → el COM que apareció."},
            {"title": "Configura la carga", "detail": "Upload Speed: 921600 · Flash Frequency: 80 MHz · Flash Size: 4MB (32Mb) · Partition Scheme: Default 4MB with spiffs."},
            {"title": "Carga el sketch", "detail": "Abre el archivo .ino, pulsa el botón de subir (→). Si se queda en 'Connecting...', mantén pulsado el botón BOOT de la placa hasta que empiece a escribir."},
            {"title": "Abre el monitor serie", "detail": "Herramientas → Monitor Serie a 115200 baudios. Verás la IP asignada o el nombre de la red 'Carrito-ESP32' si no se conectó al router."},
        ],
        "test_steps": [
            "Antes de montar: mide 5.0 V en la salida del buck con el multímetro.",
            "Conecta solo el ESP32 y comprueba que el LED de encendido permanece estable (sin reinicios).",
            "Conecta al WiFi y abre la IP en el celular: debe aparecer el panel de control.",
            "Pulsa cada flecha y confirma que la rueda correspondiente gira en el sentido correcto.",
            "Pulsa PARAR y verifica que los cuatro motores se detienen de inmediato.",
        ],
        "troubleshooting": [
            {"problem": "No aparece el puerto COM", "solution": "Cambia el cable USB (muchos cables solo cargan), instala el driver CP210x o CH341SER y prueba otro puerto del PC."},
            {"problem": "Error 'Failed to connect to ESP32: Timed out waiting for packet header'", "solution": "Mantén pulsado BOOT mientras aparece 'Connecting...' y suéltalo al iniciar la carga. También baja la velocidad a 115200."},
            {"problem": "El ESP32 se reinicia al arrancar los motores", "solution": "Es caída de tensión: añade el condensador de 470 µF en los bornes del L298N y usa cable de 20 AWG en la alimentación."},
            {"problem": "El carrito se mueve al revés", "solution": "Intercambia los dos cables del motor en OUT1/OUT2 o invierte los valores en el código (deja los pines como están)."},
            {"problem": "La página carga pero los botones no responden", "solution": "Comprueba que ENA/ENB estén conectados a GPIO32/GPIO33 y que los jumpers estén retirados."},
            {"problem": "Solo gira un lado", "solution": "Revisa la tierra común entre L298N y ESP32; sin ella las señales no tienen referencia."},
        ],
    },
}


_FIRMWARE_CODE = r"""/*
 * Carrito RC por WiFi — ESP32 DevKit V1
 * -------------------------------------------------------------
 * El ESP32 levanta un servidor web con los controles del carrito.
 * Conéctate a la red "Carrito-ESP32" (clave 12345678) y abre
 * http://192.168.4.1 en el navegador del celular.
 *
 * Placa: ESP32 Dev Module · Core Arduino-ESP32 3.x
 */

#include <WiFi.h>
#include <WebServer.h>

// ===================== RED =====================
// Si quieres usar tu router, escribe aquí tus credenciales.
// Si no conecta en 15 s, el ESP32 crea su propia red de respaldo.
const char *WIFI_SSID = "TU_RED";
const char *WIFI_PASS = "TU_CLAVE";
const char *AP_SSID   = "Carrito-ESP32";
const char *AP_PASS   = "12345678";

// ===================== PINES =====================
#define PIN_IN1 25   // Motor izquierdo, sentido A
#define PIN_IN2 26   // Motor izquierdo, sentido B
#define PIN_IN3 27   // Motor derecho, sentido A
#define PIN_IN4 14   // Motor derecho, sentido B
#define PIN_ENA 32   // PWM velocidad izquierda (quitar jumper ENA)
#define PIN_ENB 33   // PWM velocidad derecha  (quitar jumper ENB)

// ===================== AJUSTES =====================
const int PWM_FREQ = 20000;   // 20 kHz: fuera del rango audible
const int PWM_RES  = 8;       // 8 bits -> duty 0..255
const int VEL_MIN  = 90;      // por debajo de esto los motores no arrancan
const unsigned long TIMEOUT_MS = 1500;  // sin comandos -> parar

WebServer server(80);
unsigned long ultimoComando = 0;
int velocidad = 200;          // 0..255
bool enMovimiento = false;

// ===================== MOTORES =====================
// valor > 0 avanza, valor < 0 retrocede, 0 detiene.
void setMotor(int pinA, int pinB, int pinPwm, int valor) {
  valor = constrain(valor, -255, 255);
  if (valor > 0) {
    digitalWrite(pinA, HIGH);
    digitalWrite(pinB, LOW);
  } else if (valor < 0) {
    digitalWrite(pinA, LOW);
    digitalWrite(pinB, HIGH);
  } else {
    digitalWrite(pinA, LOW);
    digitalWrite(pinB, LOW);
  }
  ledcWrite(pinPwm, abs(valor));
  // Core 2.x: usa ledcWrite(canal, valor) con el canal de ledcSetup()
}

void mover(int izq, int der) {
  setMotor(PIN_IN1, PIN_IN2, PIN_ENA, izq);
  setMotor(PIN_IN3, PIN_IN4, PIN_ENB, der);
  enMovimiento = (izq != 0 || der != 0);
}

void detener() {
  mover(0, 0);
  enMovimiento = false;
}

// ===================== INTERFAZ WEB =====================
const char INDEX_HTML[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<title>Carrito ESP32</title>
<style>
  *{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
  body{margin:0;min-height:100vh;background:#0b1120;color:#e2e8f0;
       font-family:system-ui,-apple-system,'Segoe UI',sans-serif;
       display:flex;flex-direction:column;align-items:center;justify-content:center;
       padding:20px;user-select:none;touch-action:manipulation}
  h1{font-size:18px;letter-spacing:.14em;text-transform:uppercase;color:#94a3b8;margin:0 0 4px}
  #estado{font-size:13px;color:#38bdf8;height:18px;margin-bottom:18px}
  .pad{display:grid;grid-template-columns:repeat(3,84px);grid-template-rows:repeat(3,84px);gap:10px}
  button{border:0;border-radius:20px;background:#1e293b;color:#e2e8f0;font-size:26px;
         transition:background .1s, transform .05s;cursor:pointer}
  button:active{background:#38bdf8;color:#04121f;transform:scale(.95)}
  .stop{background:#7f1d1d;color:#fecaca;font-size:14px;font-weight:700;letter-spacing:.08em}
  .stop:active{background:#ef4444;color:#fff}
  .vacio{visibility:hidden}
  .vel{margin-top:22px;width:262px}
  .vel label{font-size:12px;color:#94a3b8;display:flex;justify-content:space-between}
  input[type=range]{width:100%;margin-top:8px;accent-color:#38bdf8}
</style>
</head>
<body>
  <h1>Carrito ESP32</h1>
  <div id="estado">listo</div>

  <div class="pad">
    <button class="vacio"></button>
    <button ontouchstart="ir('f')" ontouchend="ir('s')" onmousedown="ir('f')" onmouseup="ir('s')">&#9650;</button>
    <button class="vacio"></button>
    <button ontouchstart="ir('l')" ontouchend="ir('s')" onmousedown="ir('l')" onmouseup="ir('s')">&#9664;</button>
    <button class="stop" onclick="ir('s')">PARAR</button>
    <button ontouchstart="ir('r')" ontouchend="ir('s')" onmousedown="ir('r')" onmouseup="ir('s')">&#9654;</button>
    <button class="vacio"></button>
    <button ontouchstart="ir('b')" ontouchend="ir('s')" onmousedown="ir('b')" onmouseup="ir('s')">&#9660;</button>
    <button class="vacio"></button>
  </div>

  <div class="vel">
    <label><span>Velocidad</span><span id="vval">200</span></label>
    <input type="range" id="v" min="90" max="255" value="200"
           oninput="document.getElementById('vval').textContent=this.value">
  </div>

<script>
let actual = null, repeticion = null;
const estado = document.getElementById('estado');

function enviar(m){
  const v = document.getElementById('v').value;
  fetch('/cmd?m=' + m + '&v=' + v).catch(() => { estado.textContent = 'sin conexion'; });
}

function ir(m){
  clearInterval(repeticion);
  actual = m;
  enviar(m);
  if (m !== 's') {
    // reenvia mientras el boton este pulsado (watchdog de enlace)
    repeticion = setInterval(() => { if (actual) enviar(actual); }, 250);
  }
  estado.textContent = m === 's' ? 'detenido' : 'moviendo';
}

// Al soltar en cualquier parte se detiene
['touchend','touchcancel','mouseup','mouseleave'].forEach(ev =>
  document.addEventListener(ev, () => {
    if (actual && actual !== 's') { clearInterval(repeticion); ir('s'); }
  })
);
</script>
</body>
</html>
)rawliteral";

void handleRoot() {
  server.send_P(200, "text/html", INDEX_HTML);
}

void handleCmd() {
  String m = server.arg("m");
  int v = server.hasArg("v") ? server.arg("v").toInt() : velocidad;
  velocidad = constrain(v, VEL_MIN, 255);
  ultimoComando = millis();

  if (m == "f") {
    mover(velocidad, velocidad);
  } else if (m == "b") {
    mover(-velocidad, -velocidad);
  } else if (m == "l") {
    mover(-velocidad, velocidad);   // giro sobre su eje
  } else if (m == "r") {
    mover(velocidad, -velocidad);
  } else {
    detener();
  }

  server.send(200, "application/json",
              String("{\"ok\":true,\"m\":\"") + m + "\",\"v\":" + velocidad + "}");
}

void handleStop() {
  detener();
  server.send(200, "application/json", "{\"ok\":true,\"estado\":\"detenido\"}");
}

void handleStatus() {
  String json = "{";
  json += "\"wifi\":\"" + String(WiFi.status() == WL_CONNECTED ? "STA" : "AP") + "\",";
  json += "\"ip\":\"" + (WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString() : WiFi.softAPIP().toString()) + "\",";
  json += "\"rssi\":" + String(WiFi.RSSI()) + ",";
  json += "\"vel\":" + String(velocidad) + ",";
  json += "\"mov\":" + String(enMovimiento ? "true" : "false");
  json += "}";
  server.send(200, "application/json", json);
}

void handleNotFound() {
  server.send(404, "application/json", "{\"error\":\"ruta no encontrada\"}");
}

// ===================== SETUP =====================
void setup() {
  Serial.begin(115200);
  delay(200);

  pinMode(PIN_IN1, OUTPUT);
  pinMode(PIN_IN2, OUTPUT);
  pinMode(PIN_IN3, OUTPUT);
  pinMode(PIN_IN4, OUTPUT);

  // Core 3.x
  ledcAttach(PIN_ENA, PWM_FREQ, PWM_RES);
  ledcAttach(PIN_ENB, PWM_FREQ, PWM_RES);
  // Core 2.x:
  //   ledcSetup(0, PWM_FREQ, PWM_RES); ledcAttachPin(PIN_ENA, 0);
  //   ledcSetup(1, PWM_FREQ, PWM_RES); ledcAttachPin(PIN_ENB, 1);

  detener();
  Serial.println("\n=== Carrito ESP32 ===");

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("Conectando a ");
  Serial.println(WIFI_SSID);

  unsigned long inicio = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - inicio < 15000) {
    delay(300);
    Serial.print(".");
  }
  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("Conectado. Abre http://");
    Serial.println(WiFi.localIP());
  } else {
    WiFi.mode(WIFI_AP);
    WiFi.softAP(AP_SSID, AP_PASS);
    Serial.print("Red propia creada: ");
    Serial.println(AP_SSID);
    Serial.print("Abre http://");
    Serial.println(WiFi.softAPIP());
  }

  server.on("/", handleRoot);
  server.on("/cmd", handleCmd);
  server.on("/stop", handleStop);
  server.on("/status", handleStatus);
  server.onNotFound(handleNotFound);
  server.begin();
  Serial.println("Servidor web listo en el puerto 80");
}

// ===================== LOOP =====================
void loop() {
  server.handleClient();

  // Watchdog de enlace: si el celular se desconecta, frena.
  if (enMovimiento && millis() - ultimoComando > TIMEOUT_MS) {
    detener();
    Serial.println("Sin comandos: motores detenidos por seguridad");
  }
}
"""


_FIRMWARE_DATA = {
    "main_file": "carrito_esp32.ino",
    "files": [
        {
            "filename": "carrito_esp32.ino",
            "description": "Firmware completo: WiFi, servidor web, interfaz táctil y control de los dos canales del L298N.",
            "content": _FIRMWARE_CODE,
        }
    ],
    "pin_defines": [
        {"define": "PIN_IN1", "pin": "GPIO25", "function": "Sentido A del motor izquierdo"},
        {"define": "PIN_IN2", "pin": "GPIO26", "function": "Sentido B del motor izquierdo"},
        {"define": "PIN_IN3", "pin": "GPIO27", "function": "Sentido A del motor derecho"},
        {"define": "PIN_IN4", "pin": "GPIO14", "function": "Sentido B del motor derecho"},
        {"define": "PIN_ENA", "pin": "GPIO32", "function": "PWM de velocidad del lado izquierdo"},
        {"define": "PIN_ENB", "pin": "GPIO33", "function": "PWM de velocidad del lado derecho"},
    ],
    "code_notes": [
        "Cambia WIFI_SSID y WIFI_PASS por los de tu red; si no conecta en 15 s, crea la red 'Carrito-ESP32'.",
        "VEL_MIN = 90 es el umbral donde los motores TT empiezan a girar; súbelo si tu chasis pesa más.",
        "El watchdog de 1500 ms detiene los motores si el celular pierde la conexión.",
        "El PWM va a 20 kHz para que los motores no zumben de forma audible.",
        "Si tu core es 2.x, usa las líneas comentadas de ledcSetup/ledcAttachPin en setup().",
    ],
    "test_procedure": [
        "Carga el sketch y abre el monitor serie a 115200: debe imprimir la IP.",
        "Conecta el celular a la misma red y abre esa IP en el navegador.",
        "Pulsa ▲: ambas ruedas deben girar hacia adelante a velocidad media.",
        "Pulsa ◀ y ▶: el carrito debe girar sobre su eje en sentidos opuestos.",
        "Pulsa PARAR: los cuatro motores se detienen al instante.",
        "Apaga el celular y espera 2 s: el carrito debe frenar solo por el watchdog.",
    ],
    "next_steps": [
        "Añadir un sensor ultrasónico HC-SR04 en GPIO5/GPIO18 para frenar ante obstáculos.",
        "Control por joystick virtual o por los botones de volumen del celular.",
        "Telemetría de batería con un divisor resistivo en GPIO34.",
        "Actualizaciones OTA con ArduinoOTA para no desarmar el carrito al cambiar el código.",
        "Modo autónomo de seguimiento de línea con dos sensores TCRT5000.",
    ],
}


DEMO_PLAN = ProjectPlan.model_validate(_PLAN_DATA)
DEMO_FIRMWARE = FirmwarePlan.model_validate(_FIRMWARE_DATA)
