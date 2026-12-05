#!/usr/bin/env bash
# Valida que la máquina (y el repositorio) estén listos para compilar, probar y entregar RutaKids.
#   tools/validar_infraestructura.sh            # revisión rápida (sin correr pruebas)
#   tools/validar_infraestructura.sh --pruebas  # además corre tests/run_tests.sh
#   tools/validar_infraestructura.sh --apk RutaKids.apk   # además revisa permisos y firma de un APK
# Sale con 0 si no hay ✗ (los ! son avisos). Guarda el reporte en docs/operacion/reportes/.
set -uo pipefail
project="$(cd "$(dirname "$0")/.." && pwd)"
GODOT="${GODOT:-godot}"
run_tests=0; apk=""
while (($#)); do
  case "$1" in
    --pruebas) run_tests=1 ;;
    --apk) apk="${2:-}"; shift ;;
    *) echo "Uso: $0 [--pruebas] [--apk archivo.apk]" >&2; exit 2 ;;
  esac; shift
done
mkdir -p "$project/docs/operacion/reportes"
report="$project/docs/operacion/reportes/validacion_$(date +%Y%m%d_%H%M%S).txt"
fail=0; warn=0
say() { echo "$@" | tee -a "$report"; }
ok()   { say "  ✓ $*"; }
bad()  { say "  ✗ $*"; fail=$((fail+1)); }
note() { say "  ! $*"; warn=$((warn+1)); }

say "Validación de infraestructura — RutaKids — $(date '+%Y-%m-%d %H:%M')"
say "Equipo: $(uname -s) $(uname -m)"

say; say "1. Herramientas"
if v="$("$GODOT" --version 2>/dev/null | head -1)" && [[ -n "$v" ]]; then
  [[ "$v" == 4.7.2* ]] && ok "Godot $v" || bad "Godot $v (se necesita 4.7.2)"
else bad "Godot no está en el PATH (o usa GODOT=/ruta)"; fi
tpl=0
for d in "$HOME/.local/share/godot/export_templates/4.7.2.stable" \
         "$HOME/Library/Application Support/Godot/export_templates/4.7.2.stable" \
         "${APPDATA:-/nonexistent}/Godot/export_templates/4.7.2.stable"; do [[ -d "$d" ]] && tpl=1; done
((tpl)) && ok "Plantillas de exportación 4.7.2" || note "No se encontraron plantillas de exportación 4.7.2 (solo hacen falta para exportar)"
if command -v java >/dev/null; then
  jv="$(java -version 2>&1 | head -1 | sed -E 's/.*"([0-9]+).*/\1/')"
  [[ "$jv" =~ ^[0-9]+$ && "$jv" -ge 17 ]] && ok "JDK $jv" || bad "JDK $jv (se necesita 17 o más nuevo)"
else bad "Java no está instalado (Gradle necesita JDK 17+)"; fi
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
[[ -z "$sdk" && -f "$project/native/android/local.properties" ]] && sdk="$(sed -n 's/^sdk.dir=//p' "$project/native/android/local.properties" | tr -d '\r')"
if [[ -n "$sdk" && -d "$sdk" ]]; then
  ok "Android SDK: $sdk"
  [[ -d "$sdk/ndk/30.0.16248370" ]] && ok "NDK 30.0.16248370" || note "Falta el NDK 30.0.16248370"
else note "Android SDK no encontrado (ANDROID_HOME o native/android/local.properties)"; fi
command -v python3 >/dev/null || command -v python >/dev/null && ok "Python 3" || note "Python no encontrado (solo para regenerar voces y textos)"
command -v ffmpeg >/dev/null && ok "ffmpeg" || note "ffmpeg no encontrado (solo para regenerar audio)"
if [[ "$(uname -s)" == Darwin ]]; then
  command -v xcodebuild >/dev/null && ok "Xcode" || bad "Falta Xcode (iOS)"
  command -v xcodegen >/dev/null && ok "XcodeGen" || bad "Falta XcodeGen (brew install xcodegen)"
else note "iOS solo se compila en Mac: omitido"; fi

say; say "2. Espacio y repositorio"
free_gb="$(df -Pk "$project" | awk 'NR==2{printf "%d", $4/1048576}')"
((free_gb >= 10)) && ok "${free_gb} GB libres" || bad "Solo ${free_gb} GB libres (se recomiendan 10 GB para compilar Android)"
[[ -f "$project/project.godot" ]] && ok "project.godot presente" || bad "No es la raíz del proyecto"
if command -v git >/dev/null && git -C "$project" rev-parse >/dev/null 2>&1; then
  [[ -z "$(git -C "$project" status --porcelain)" ]] && ok "Repositorio limpio ($(git -C "$project" rev-parse --short HEAD))" \
    || note "Hay cambios sin commit: el build saldría con '-mod'"
fi
grep -q 'const BUILD := "dev"' "$project/build_info.gd" && ok "build_info.gd en \"dev\"" || bad "build_info.gd quedó con una versión escrita"
py="$(command -v python3 || command -v python || true)"
if [[ -n "$py" ]]; then
  "$py" "$project/tools/gen_strings.py" --check >/dev/null 2>&1 && ok "Textos nativos al día (gen_strings --check)" || bad "Los textos nativos no coinciden con i18n/textos.csv"
fi

say; say "3. Reglas del proyecto (sin internet ni permisos)"
man="$project/native/android/app/src/main/AndroidManifest.xml"
if grep -q "uses-permission" "$man"; then bad "El manifest de Android declara permisos"; else ok "AndroidManifest sin <uses-permission>"; fi
if grep -rq "NS[A-Za-z]*UsageDescription" "$project/native/ios/project.yml"; then bad "iOS declara permisos (NS…UsageDescription)"; else ok "iOS sin permisos"; fi
if grep -rEq "HTTPRequest|HTTPClient|WebSocketPeer" "$project/autoload" "$project/scenes" "$project/levels" 2>/dev/null; then bad "Hay código de red en Godot"; else ok "Sin código de red en Godot"; fi

if [[ -n "$apk" ]]; then
  say; say "4. APK: $apk"
  [[ -f "$apk" ]] || bad "No existe el archivo" 
  bt="$(ls -d "${sdk:-/nonexistent}"/build-tools/*/ 2>/dev/null | tail -1)"
  if [[ -f "$apk" && -n "$bt" ]]; then
    perms="$("${bt}aapt2" dump permissions "$apk" 2>/dev/null)"
    echo "$perms" | grep -q "android.permission.INTERNET" && bad "El APK pide INTERNET" || ok "El APK no pide INTERNET"
    sig="$("${bt}apksigner" verify --print-certs "$apk" 2>&1)"
    echo "$sig" | grep -q "Android Debug" && bad "El APK está firmado con la llave de depuración" || ok "Firma distinta de la de depuración"
    say "  tamaño: $(du -h "$apk" | cut -f1)"
  else note "No hay build-tools para revisar el APK"; fi
fi

if ((run_tests)); then
  say; say "5. Pruebas automáticas"
  if "$project/tests/run_tests.sh" >>"$report" 2>&1; then ok "Suite completa sin fallas"; else bad "Fallan pruebas (ver el reporte)"; fi
fi

say; say "Resultado: $fail error(es), $warn aviso(s). Reporte: ${report#$project/}"
exit $((fail > 0))
