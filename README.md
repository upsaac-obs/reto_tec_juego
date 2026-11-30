# RutaKids

Juego para celular y tablet hecho para **Fundación ADO**. Niñas y niños de 4 a 13 años manejan un auto visto desde arriba por una ciudad inspirada en Puebla. Cada nivel enseña un punto del **decálogo de movilidad** con la ayuda de un copiloto ajolote que explica, con voz y texto, qué se hizo bien y qué no.

- **Plataformas:** Android 7.0 o más nuevo, iOS y iPadOS 17 o más nuevo.
- **Sin internet, sin anuncios y sin datos personales.** La app no le pide ningún permiso al dispositivo.
- **Dos modos de edad:** Peque (4 a 7 años) y Grande (8 a 13).
- **9 niveles jugables:** el tutorial y 8 hábitos del decálogo.
- **Modo kiosco** para museos y terminales.

## Documentación

| Documento | Para quién | Qué tiene |
| --- | --- | --- |
| [Manual de usuario](docs/manual_usuario.md) | Familias, docentes y personal de la fundación | Cómo se juega, los niveles, el garaje, Tutores y el modo kiosco |
| [Manual de instalación](docs/manual_instalacion.md) | Quien instala la app | Instalar en Android y en iPhone o iPad, preparar una tablet de kiosco y compilar desde el código |
| [Manual técnico](docs/manual_tecnico.md) | Quien mantenga el proyecto | Arquitectura, estructura del código, cómo agregar un nivel, pruebas y herramientas |
| [Licencias y créditos](docs/licencias.md) | Todos | Qué se usó de terceros y con qué permiso |
| [Índice de documentos](docs/README.md) | Todos | Diseño del juego, arquitectura, plan de pruebas e historial del proyecto |

## Inicio rápido

**Para jugar:** instala el APK en Android o compila la app de iOS. Los pasos están en el [manual de instalación](docs/manual_instalacion.md).

**Para desarrollar:**

```bash
git clone https://github.com/upsaac-obs/reto_tec_juego.git rutakids
cd rutakids
tests/run_tests.sh                     # pruebas automáticas (Godot 4.7.2 en el PATH)
godot --path . -- --fake-level=1       # juega el nivel 1 sin la app nativa
```

## Cómo está hecho

La app es **nativa en cada plataforma** y **Godot solo corre los niveles**:

| Parte | Tecnología |
| --- | --- |
| Inicio, edad, mapa de niveles, garaje, Tutores, kiosco y guardado | Android: Kotlin y Jetpack Compose · iOS: Swift y SwiftUI |
| Niveles: manejo, reglas, copiloto y tarjeta del hábito | Godot 4.7.2 con GDScript, incrustado en las dos apps |
| Comunicación entre las dos partes | `RutaBridge`, mensajes JSON (contrato en [`docs/tecnico/arquitectura.md`](docs/tecnico/arquitectura.md)) |

## Estructura del repositorio

```text
autoload/        servicios globales de Godot: GameState, Feedback, AudioManager, BridgeClient
scenes/          escenas de Godot: nivel base, auto, piezas de reglas, actores, HUD, créditos
levels/          los niveles (level_00.tscn … level_08.tscn)
data/            datos de cada nivel (level_XX.tres) y su decorado (themes/)
resources/       tipos de datos: LevelData y LevelTheme
assets/          arte, voces, música y efectos
i18n/            textos.csv: todos los textos del juego y de los menús
native/android/  app de Android (Android Studio)
native/ios/      app de iOS (Xcode, se genera con XcodeGen)
tests/           pruebas automáticas (tests/run_tests.sh)
tools/           herramientas: voces, música, efectos, textos, arte, constructor de niveles
docs/            manuales, diseño, arquitectura, pruebas e historial del proyecto
```

## Pruebas

```bash
tests/run_tests.sh                 # todo, en paralelo (~30 s)
tests/run_tests.sh --only=bus      # solo los archivos tests/test_*bus*.gd
tests/run_tests.sh --fast          # todo menos las pruebas lentas
```

La suite completa (746 pruebas) debe terminar con `0 fallan`. Cada corrida deja su log en `tests/resultados/`. El detalle está en el [manual técnico](docs/manual_tecnico.md#pruebas).

## Equipo

- **Dirección, producción y desarrollo principal:** Dylan Isaac Mancilla López
- **Integrantes:** Dylan Isaac Mancilla López, José Paulo Vélez Ortiz, Angel Mael Vera Carpio y Diego Sánchez López
- **En colaboración con:** Fundación ADO

Se usan los colores de ADO, pero no su logo, su camión ni su terminal.
