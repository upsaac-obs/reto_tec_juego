# Validación de la infraestructura computacional

Qué se necesita para **compilar y probar** RutaKids y qué se necesita en los **dispositivos** donde corre. Como la app no usa servidores, la infraestructura son: la máquina de compilación, el repositorio y los celulares/tablets.

## 1. Script de validación

```bash
tools/validar_infraestructura.sh                    # revisión rápida
tools/validar_infraestructura.sh --pruebas          # + suite de pruebas (~30 s)
tools/validar_infraestructura.sh --apk RutaKids.apk # + permisos y firma de un APK
```

Imprime ✓ (bien), ! (aviso) y ✗ (error), y guarda el reporte en `docs/operacion/reportes/`. Sale con código distinto de 0 si hay ✗. Solo lee: no modifica nada.

Revisa: Godot 4.7.2 y plantillas, JDK 17+, Android SDK y NDK `30.0.16248370`, Python y ffmpeg, Xcode y XcodeGen (en Mac), 10 GB libres, repositorio limpio, `build_info.gd` en `"dev"`, textos nativos al día, **ausencia de permisos y de código de red**, y opcionalmente el APK final.

## 2. Máquina de compilación

| Recurso | Mínimo | Para qué |
| --- | --- | --- |
| Sistema | Windows, Linux o macOS (iOS solo macOS) | — |
| Godot | 4.7.2 + plantillas 4.7.2 | Exportar y probar |
| JDK | 17 o más nuevo | Gradle |
| Android SDK | `compileSdk` 37, NDK 30.0.16248370 | App de Android |
| Xcode + XcodeGen | Reciente | App de iOS |
| Disco libre | 10 GB | SDK, NDK y builds |
| CPU | 4 núcleos recomendados | La suite usa núcleos − 2 procesos de Godot |

## 3. Dispositivos destino

| Plataforma | Mínimo | Probado en | Pendiente |
| --- | --- | --- | --- |
| Android | 7.0 (API 24), arm64 o armv7 | Samsung Galaxy A15 (SM-A155M) | Un equipo de gama aún más baja |
| iPhone / iPad | iOS / iPadOS 17 | — | **Medir en dispositivo real** (el simulador no corre Godot) |

Reglas de aceptación del dispositivo antes de entregarlo:

- [ ] Sistema en la versión mínima o superior.
- [ ] Al menos 500 MB libres (APK de hasta 150 MB + datos).
- [ ] La app abre y muestra el menú en menos de 3 s.
- [ ] Sonido funcional (la voz del copiloto es parte del juego).
- [ ] Kiosco: se mantiene cargando, bloqueo automático al máximo, pantalla fijada.

## 4. Validación del repositorio y las reglas del proyecto

| Verificación | Cómo | Esperado |
| --- | --- | --- |
| Pruebas automáticas | `tests/run_tests.sh` | `0 fallan` (746 pruebas según el README) |
| Textos sincronizados | `python3 tools/gen_strings.py --check` | Sin "Desactualizado" |
| Sin permisos Android | `aapt2 dump permissions` sobre el APK | Solo `…DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` |
| Sin permisos iOS | `native/ios/project.yml` | Sin `NS…UsageDescription` |
| Firma de release | `apksigner verify --print-certs` | No dice `CN=Android Debug` |
| Versión del build | `build_info.gd` | `"dev"` en el repo; commit corto en el build |

## 5. Resultado de la validación (4 dic 2026, equipo de desarrollo Windows)

Corrida de `tools/validar_infraestructura.sh` en el equipo Windows del proyecto:

| Elemento | Estado |
| --- | --- |
| Reglas del proyecto (sin permisos ni red en Android, iOS y Godot) | ✓ |
| `build_info.gd` en `"dev"`, espacio en disco | ✓ |
| Python 3 | ✓ |
| Godot, JDK y Android SDK | ✗ No están en el PATH de este equipo: no se puede compilar aquí hasta instalarlos |
| ffmpeg, plantillas de exportación | ! Faltan (solo para regenerar audio / exportar) |
| iOS | ! Se omite: requiere Mac |
| **Textos nativos vs `textos.csv`** | ✗ **Desactualizados**: faltan en `strings.xml` y `Localizable.strings` los créditos de voz (ElevenLabs) y de música. Se corrige con `python3 tools/gen_strings.py` |

Los ✗ de herramientas dependen del equipo en que se corra; el de textos es del repositorio y debe resolverse antes de entregar.
