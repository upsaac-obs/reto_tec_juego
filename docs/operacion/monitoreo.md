# Monitoreo de la infraestructura computacional

## 1. Principio: monitorear sin telemetría

RutaKids **no usa internet, no tiene analíticas y no recoge datos personales** (REQ-5 y REQ-6). Por eso **no se agrega** ningún agente de monitoreo remoto, crash reporter con red ni envío de métricas: violaría las reglas del proyecto y el compromiso con la fundación.

El monitoreo se hace de tres formas, todas locales o manuales:

1. **Del proyecto** (automático): pruebas, validación y logs.
2. **Del dispositivo** (manual, con herramientas del sistema).
3. **De la flota de tablets** (registro y revisión periódica).

## 2. Monitoreo del proyecto

| Qué | Cómo | Cuándo | Umbral |
| --- | --- | --- | --- |
| Pruebas automáticas | `tests/run_tests.sh` → log en `tests/resultados/` con fecha y commit | Antes de cada cambio y de cada release | `0 fallan` |
| Estado de la infraestructura | `tools/validar_infraestructura.sh` → `docs/operacion/reportes/` | Antes de cada release | 0 ✗ |
| Textos al día | `tools/gen_strings.py --check` | Antes de cada release | Sin diferencias |
| Contrato del puente | `tests/test_bridge.gd`, `test_host_bridge.gd` | En cada corrida | Verdes |
| Decorado ≤ 320 sprites por nivel | `tests/test_decor.gd` | En cada corrida | Verde |

## 3. Monitoreo en el dispositivo

Con un cable USB en pruebas y en el piloto (nunca como servicio en producción).

### Android

```bash
adb shell dumpsys meminfo org.fundacionado.rutakids | head -30   # memoria (referencia: ~250 MB)
adb shell dumpsys gfxinfo org.fundacionado.rutakids              # cuadros y jank (meta: 60 fps, nunca < 30)
adb shell dumpsys batterystats org.fundacionado.rutakids         # consumo
adb logcat -s godot:V RutaBridge:V AndroidRuntime:E              # errores y cierres
adb shell dumpsys package org.fundacionado.rutakids | grep -E "versionName|versionCode"
```

### iOS / iPadOS

Xcode → *Debug Navigator* (CPU, memoria, energía) e *Instruments* (Time Profiler, Allocations). Cierres: *Ajustes → Privacidad → Análisis y mejoras → Datos de análisis* (solo local).

### Señales que genera el propio juego

El puente ya reporta eventos que sirven para diagnóstico en pruebas: `engine_ready` (con la versión del build), `bridge_error` (con código: `invalid_json`, `unknown_level`, `level_not_built`…) e `inactivity_timeout` (kiosco). Se ven en `logcat` o en la consola de Xcode.

## 4. Registro de dispositivos

Hoja simple (Excel o papel) que lleva la fundación. **Solo datos del equipo, nunca de los niños.**

| Campo | Ejemplo |
| --- | --- |
| Etiqueta del equipo | TAB-03 museo Puebla |
| Modelo y sistema | Samsung Galaxy Tab A9, Android 14 |
| Versión de RutaKids | 1.0 (build `a1b2c3d`) |
| Modo | Kiosco / personal |
| Fecha de instalación | 2026-12-10 |
| Última revisión y quién | 2026-12-17, Ana |
| Incidencias | Ninguna |

## 5. Rutina de revisión de tablets de kiosco

| Frecuencia | Revisión |
| --- | --- |
| **Diaria** (al abrir) | Carga conectada, pantalla fijada, la app abre en < 3 s, suena la voz, un nivel corto se juega completo |
| **Semanal** | Versión instalada igual en todas las tablets, espacio libre > 500 MB, reiniciar la tablet, limpiar pantalla |
| **Mensual** | Actualizaciones del sistema **desactivadas o probadas en una tablet antes**, batería (si se hincha, retirar), revisar el registro de incidencias |

## 6. Indicadores y umbrales

| Indicador | Meta | Alerta | Cómo se mide |
| --- | --- | --- | --- |
| Tiempo a menú visible | < 3 s | > 3 s | Cronómetro / `logcat` (A15: 1.9 s) |
| Tiempo a `engine_ready` | < 5 s | > 5 s | `logcat` (A15: 3.7 s) |
| Memoria | < 300 MB estable | Sube en cada nivel | `dumpsys meminfo` tras 10 ciclos (A15: 247 → 253 MB) |
| Cuadros | 60 fps | < 30 fps | `dumpsys gfxinfo` |
| Cierres | 0 | Cualquiera | `logcat` / Datos de análisis |
| Pruebas | 0 fallan | ≥ 1 | `run_tests.sh` |

## 7. Si algún día se quisiera telemetría

Requeriría decisión explícita de la fundación, aviso de privacidad, cambiar REQ-5/REQ-6, permiso de INTERNET (hoy un criterio de rechazo del APK) y revisión de la tienda. No está planeado.
