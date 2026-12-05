# Plan de migración de RutaKids

Cómo se pasa RutaKids del entorno de desarrollo al uso real en Fundación ADO, sin perder el avance de los niños y sin romper la regla de **cero internet y cero datos personales**.

## 1. Alcance

Hay tres migraciones distintas. Cada una tiene su propio riesgo.

| # | Migración | De → A | Riesgo |
| --- | --- | --- | --- |
| M1 | **Arquitectura** | Prototipo todo en Godot (menús, guardado y niveles) → apps nativas (Kotlin/Swift) con Godot solo para los niveles | Alto: el guardado y los menús se reescribieron |
| M2 | **Entrega** | Repositorio y builds de desarrollo → APK firmado, `.aab` o app de iOS en los dispositivos de la fundación | Medio: firma, permisos y tamaño |
| M3 | **Versiones futuras** | v1.0 → v1.x en dispositivos ya instalados (celulares y tablets de kiosco) | Medio: no perder estrellas ni dejar tablets en versiones distintas |

M1 ya está hecha (ver [arquitectura](../tecnico/arquitectura.md)); este plan registra lo que quedó pendiente y fija el procedimiento de M2 y M3.

## 2. Inventario de lo que se migra

| Elemento | Dónde vive hoy | Se conserva al actualizar |
| --- | --- | --- |
| Niveles, reglas, copiloto, arte, audio | `main.pck` (iOS) / `assets/` de la app (Android) | Se reemplaza completo con la app |
| Estrellas, puntos, faltas, modo y silencio | Android: `SettingsStore.kt` · iOS: `ProgressStore.swift` (almacenamiento local de cada app) | **Sí**, mientras se instale con la misma llave de firma / mismo Bundle ID |
| Textos | `i18n/textos.csv` → generados a `strings.xml` y `Localizable.strings` | Se regeneran con `tools/gen_strings.py` |
| Llave de firma Android | Fuera de git (`rutakids-release.jks`, `keystore.properties`) | **Debe respaldarse**: sin ella no hay actualización posible |
| Cuenta de Apple / Team | Xcode | Cuenta de pago de la fundación para tablets de museo |

No hay servidores, bases de datos ni cuentas de usuario que migrar. Por diseño no se guarda ningún dato personal (REQ-6).

## 3. Fases

### Fase 0 — Preparación (antes de tocar dispositivos)

- [ ] Correr `tools/validar_infraestructura.sh --pruebas` en la máquina de compilación ([validación](validacion_infraestructura.md)). Debe salir sin ✗.
- [ ] Regenerar textos nativos: `python3 tools/gen_strings.py` y confirmar `--check` limpio (hoy está **desactualizado**: faltan los créditos de voz y música en las apps nativas).
- [ ] Crear la llave de firma de Android y guardar **dos copias** y sus contraseñas en un lugar de la fundación.
- [ ] Definir cuenta de Apple de pago para las tablets fijas.
- [ ] Congelar versión: subir `versionCode` / `versionName` en `native/android/app/build.gradle.kts` y la versión de `native/ios/project.yml`.
- [ ] Etiquetar en git (`git tag v1.0.0`) para que `build_info.gd` quede ligado a un commit conocido.

### Fase 1 — Piloto (1 a 3 dispositivos)

1. Compilar con `tools/export_all.sh` y firmar el release.
2. Revisar permisos y firma del APK (`--apk`, ver [validación](validacion_infraestructura.md)).
3. Instalar según el [manual de instalación](../manual_instalacion.md) en: un Android de gama baja, un Android reciente y un iPad.
4. Jugar los 9 niveles en Peque y Grande, activar y salir del kiosco, mandar la app a segundo plano a mitad de un nivel.
5. Criterio de paso: ver [calidad de servicio](calidad_servicio.md), sección 3.

### Fase 2 — Despliegue

1. Instalar en el resto de dispositivos, en lotes, anotando en el [registro de dispositivos](monitoreo.md#4-registro-de-dispositivos) la versión de cada uno.
2. Tablets de kiosco: fijar pantalla (Android) o Acceso Guiado (iPad), dejar cargando y probar un nivel completo.
3. Entregar a la fundación: APK/`.aab`, manuales, llave respaldada, `docs/licencias.md`.

### Fase 3 — Cierre y soporte

- Una semana de observación con el [monitoreo](monitoreo.md) manual.
- Acta de entrega y congelamiento de la rama `main`.

## 4. Actualizaciones futuras (M3)

1. **Siempre** con la misma llave (Android) y el mismo Bundle ID (iOS). Si no, el sistema obliga a desinstalar y **se pierden las estrellas**.
2. Subir `versionCode` en cada release (Android no instala uno igual o menor).
3. Antes de actualizar tablets de kiosco, actualizar **una** y probarla un día.
4. Si cambia el formato de lo que se guarda, la app nueva debe leer el guardado viejo. Hoy no hay número de versión en el guardado: **agregarlo antes de cambiar el formato** (pendiente).
5. Mantener la misma versión de Godot en Android, iOS y las pruebas (hoy 4.7.2). Nadie la cambia sin probar las dos plataformas (H9).

## 5. Plan de regreso (rollback)

| Situación | Acción |
| --- | --- |
| Una versión nueva falla en un dispositivo | Android: Android no deja instalar un `versionCode` menor encima, así que se publica el código anterior con un `versionCode` **mayor**. iOS: reinstalar la compilación anterior desde Xcode / TestFlight |
| Se perdió la llave de firma | No hay regreso: hay que publicar con otra llave, desinstalar y perder las estrellas. Por eso el respaldo es obligatorio |
| Falla la arquitectura híbrida en iOS | Regla H13: documentada en la [arquitectura](../tecnico/arquitectura.md); no se vuelve a todo-Godot sin decisión del equipo |
| Tablet de kiosco no responde | Reiniciar; si persiste, quitar la fijación de pantalla (Atrás + Recientes) y reinstalar |

Conservar siempre el último APK/IPA bueno y su commit (`git tag`).

## 6. Riesgos

| Riesgo | Probabilidad | Impacto | Mitigación |
| --- | --- | --- | --- |
| Pérdida de la llave de Android | Baja | Alto | Dos copias fuera del equipo de desarrollo |
| iOS sin mediciones en dispositivo real (arranque, memoria, 10 ciclos) | Alta | Medio | Medir en iPad real en la Fase 1 antes de entregar |
| APK de 150 MB en celulares con poco espacio | Media | Medio | Publicar `.aab` (≈78 MB por arquitectura) o instalar solo arm64 |
| Apple ID gratuito: la app caduca a los 7 días | Alta si no hay cuenta de pago | Alto en kiosco | Cuenta de Apple Developer de la fundación |
| Textos nativos desfasados del CSV | **Ocurre hoy** | Bajo | `gen_strings.py --check` en la Fase 0 |
| Cierres por memoria en gama baja (Godot + menú nativo) | Media | Alto | Godot vuelve a `idle.tscn` entre niveles; probar en el equipo más barato |

## 7. Responsables

| Tarea | Responsable sugerido |
| --- | --- |
| Compilar, firmar y etiquetar | Desarrollo principal |
| Pruebas del piloto | Equipo de QA / integrantes |
| Instalación y registro de dispositivos | Personal de la fundación con apoyo del equipo |
| Resguardo de llave y cuentas | Fundación ADO |
