# Manual de instalación de RutaKids

| Si quieres… | Ve a |
| --- | --- |
| Instalar el juego en un celular o tablet Android | [1. Android](#1-instalar-en-android) |
| Instalar el juego en un iPhone o iPad | [2. iPhone y iPad](#2-instalar-en-iphone-o-ipad) |
| Revisar que la app no pida permisos | [3. Revisión antes de entregar](#3-revisión-antes-de-entregar) |
| Dejar una tablet fija en un museo o terminal | [4. Tablet de kiosco](#4-preparar-una-tablet-de-kiosco) |
| Compilar desde el código | [5. Compilar desde el código](#5-compilar-desde-el-código) |

**Requisitos de los dispositivos:** Android 7.0 o más nuevo (celulares nuevos y viejos: arm64 y armv7) · iOS / iPadOS 17 o más nuevo. El juego no necesita internet después de instalarlo.

---

## 1. Instalar en Android

### Con el archivo APK

1. Copia el archivo `RutaKids.apk` al celular (cable USB, Google Drive, correo, etc.).
2. Ábrelo desde la app de **Archivos**.
3. Si Android avisa que no puede instalar apps de origen desconocido, toca **Configuración** y activa **Permitir de esta fuente**. Regresa e instala.
4. Abre **RutaKids** desde el menú de apps.

Para actualizar, instala el APK nuevo encima: se conservan las estrellas. Solo se puede actualizar con un APK **firmado con la misma llave** (ver [5.3](#53-android-release-firmado)).

### Con un cable y una computadora (adb)

```bash
adb install -r RutaKids.apk
```

En el celular hay que activar las *Opciones de desarrollador* y la *Depuración USB* (o la depuración inalámbrica, con `adb pair` y `adb connect`).

---

## 2. Instalar en iPhone o iPad

La app de iOS se instala **desde una Mac con Xcode**: no hay un archivo para descargar.

| Forma | Para qué | Qué se necesita |
| --- | --- | --- |
| **Xcode con un Apple ID gratuito** | Pruebas en un dispositivo propio | La app deja de abrir a los **7 días**; se vuelve a instalar igual |
| **Apple Developer Program** (cuenta de pago de la fundación) | Tablets de museo o distribución | La instalación dura un año (*Ad Hoc*) o se reparte por TestFlight o App Store |

### Pasos en la Mac

1. Instala **Xcode** (App Store), **Homebrew** (https://brew.sh) y **XcodeGen**: `brew install xcodegen`.
2. Instala **Godot 4.7.2** para macOS y sus **plantillas de exportación** (en Godot: *Editor → Administrar plantillas de exportación → Descargar e instalar*).
3. Descarga el código y prepara el proyecto:

   ```bash
   git clone https://github.com/upsaac-obs/reto_tec_juego.git rutakids
   cd rutakids
   GODOT=/Applications/Godot.app/Contents/MacOS/Godot tools/export_all.sh --ios   # crea main.pck
   cd native/ios
   xcodegen generate
   open RutaKids.xcodeproj
   ```

4. En Xcode, inicia sesión con la cuenta de Apple (*Settings → Accounts*).
5. Elige el target **RutaKids** → *Signing & Capabilities* → **Team**.
6. En el iPhone o iPad: *Ajustes → Privacidad y seguridad → Modo de desarrollador* activado.
7. Conecta el dispositivo por cable, elígelo arriba como destino y presiona **▶︎**.

> **Importante:** cada vez que cambie el juego hay que volver a correr `tools/export_all.sh --ios` antes de compilar. Si no, el iPhone se queda con el `main.pck` anterior.

La primera vez Xcode descarga el paquete **SwiftGodotKit** (tarda varios minutos). La guía completa está en [`native/ios/README.md`](../native/ios/README.md).

---

## 3. Revisión antes de entregar

La app **no debe pedir ningún permiso** (ni internet, ni cámara, ni micrófono, ni ubicación). En Android, revisa el APK final:

```bash
AAPT2=$(ls -d "$ANDROID_HOME"/build-tools/*/ | tail -1)aapt2
$AAPT2 dump permissions RutaKids.apk
```

Lo único que debe salir es `org.fundacionado.rutakids.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`, que es interno de la app (lo agrega AndroidX). Si aparece `android.permission.INTERNET`, el APK no se entrega.

En iOS la app no declara ningún permiso (`native/ios/project.yml` no tiene claves `NS…UsageDescription`).

---

## 4. Preparar una tablet de kiosco

### En la app

1. Abre RutaKids.
2. Mantén presionado el **engrane 3 segundos** para abrir **Tutores**.
3. Activa **Modo kiosco**: todos los niveles quedan abiertos, no se guarda nada, se oculta *Salir* y a los 60 segundos sin tocar vuelve al inicio.

### En el dispositivo

**Android (fijar pantalla):**

1. *Ajustes → Seguridad* (o *Seguridad y privacidad → Más ajustes*) → **Fijar apps** → activado.
2. Al activar el kiosco en Tutores, Android pregunta si se fija la pantalla: **acepta**.
3. Para soltarla: desactiva el kiosco en Tutores, o usa el gesto del sistema (*Atrás + Recientes* a la vez).

**iPad (Acceso Guiado):**

1. *Ajustes → Accesibilidad → Acceso Guiado* → activado, y pon un **código**.
2. Abre RutaKids y presiona **tres veces** el botón lateral (o el botón de inicio). Toca **Iniciar**.
3. Para salir: tres veces el botón otra vez y el código.

**Recomendaciones:**

- Deja el dispositivo **cargando** y con el brillo automático.
- Desactiva el bloqueo automático de la pantalla o ponlo en el máximo.
- Prueba un nivel completo antes de dejar la tablet sola.

---

## 5. Compilar desde el código

### 5.1 Qué se necesita

| Herramienta | Versión | Para |
| --- | --- | --- |
| Godot | **4.7.2** con plantillas de exportación | Exportar el juego (las dos apps) y correr las pruebas |
| Android SDK + NDK | NDK `30.0.16248370`, `compileSdk` 37 | App de Android |
| JDK | 17 o más nuevo | Gradle |
| Xcode + XcodeGen | Xcode reciente | App de iOS (solo en Mac) |
| Python 3 + ffmpeg | — | Solo para regenerar voces, música, efectos o textos |

En `native/android/local.properties` (no va en git) se pone `sdk.dir=/ruta/al/Android/Sdk`.

### 5.2 Android de prueba (debug)

```bash
tools/export_all.sh --android                  # exporta Godot a native/android/app/src/main/assets/
cd native/android
./gradlew assembleDebug                        # app/build/outputs/apk/debug/app-debug.apk
./gradlew assembleDebug -Pabis=arm64-v8a       # solo celulares nuevos, más rápido
```

### 5.3 Android release (firmado)

La llave de firma **nunca** se sube a git. **Si se pierde, la app instalada ya no se puede actualizar**: guarda una copia y las contraseñas en un lugar seguro de la fundación.

```bash
cd native/android
keytool -genkeypair -v -keystore rutakids-release.jks -alias rutakids \
        -keyalg RSA -keysize 4096 -validity 10000          # una sola vez
cp keystore.properties.example keystore.properties          # y llena las contraseñas
cd ../.. && tools/export_all.sh --android && cd native/android
./gradlew assembleRelease                                   # app/build/outputs/apk/release/app-release.apk
./gradlew bundleRelease                                     # .aab para Google Play
```

Si falta `keystore.properties`, Gradle firma con la llave de depuración y avisa: sirve para probar, **no para entregar**. Verifica la firma con `apksigner verify --print-certs app-release.apk` (no debe decir `CN=Android Debug`).

Tamaño aproximado: ~150 MB con arm64 + armv7, ~78 MB solo arm64.

### 5.4 iOS

Ver la [sección 2](#2-instalar-en-iphone-o-ipad) y [`native/ios/README.md`](../native/ios/README.md).

### 5.5 Correr las pruebas antes de compilar

```bash
tests/run_tests.sh
```

Debe terminar con `0 fallan`. Ver el [manual técnico](manual_tecnico.md#pruebas).
