# Licencias y créditos de terceros

Todo lo que RutaKids usa de terceros se puede incluir en la app. Los créditos también se muestran en el juego, al terminar el nivel 8.

| Qué | De dónde | Licencia o permiso | Notas |
| --- | --- | --- | --- |
| Motor del juego | [Godot Engine](https://godotengine.org) 4.7.2 | MIT | Hay que conservar el aviso de copyright de Godot |
| Fuente | [Fredoka](https://fonts.google.com/specimen/Fredoka) | SIL Open Font License 1.1 | El texto de la licencia va junto a la fuente (`native/android/app/src/menu/assets/fredoka_OFL.txt`, `native/ios/RutaKids/Resources/Fonts/Fredoka_OFL.txt`) |
| Voz del copiloto | [ElevenLabs](https://elevenlabs.io), voz *Gaby* de la Voice Library, modelo Eleven v4 | Plan de pago (Starter): incluye uso comercial y no exige atribución | Generadas el 29 nov 2026 con plan de pago. **Guardar la factura** como respaldo. Revisar el *Voice Library Addendum* de los términos de ElevenLabs antes de publicar |
| Música | [OpenGameArt.org](https://opengameart.org) | CC0 (dominio público) | No exige crédito; aun así se da |
| Paleta de colores | Fundación ADO | Uso acordado con la fundación | Sin logo, camión ni terminal de ADO |

## Música

| Canción | Autor | Dónde suena | Fuente |
| --- | --- | --- | --- |
| Pure Raceway | MintoDog | Niveles (al azar) | https://opengameart.org/content/pure-raceway |
| Happy Beat | burabotti | Niveles (al azar) | https://opengameart.org/content/happy-beat |
| The Arplands | lordzintick | Niveles (al azar) y créditos | https://opengameart.org/node/192583 |
| Funked Up | Joth | Niveles (al azar) | https://opengameart.org/content/funked-up |
| Happy Clappy Loop | Owlish Media | Menú y mapa | https://opengameart.org/content/happy-clappy-loop |

Archivos: `assets/audio/musica/` (en el juego) y `menu_music.m4a` (en las apps nativas).

## Hecho por el equipo

- **Código:** Godot (GDScript), Android (Kotlin) e iOS (Swift).
- **Efectos de sonido:** sintetizados con `tools/gen_sfx.py` y `tools/menu_sounds.sh`.
- **Jingle del menú:** sintetizado con `tools/gen_music.py`.
- **Arte:** ilustraciones generadas con herramientas de IA (Pixel Engine, Gemini y Codex; ver `docs/diseno/arte_v2/`), revisadas e integradas por el equipo, más sprites dibujados por código (`tools/art/`: señales, túnel, tiles).

## Cómo agregar algo de terceros

1. Revisa que su licencia permita usarlo en una app que se distribuye (CC0, CC-BY, MIT, OFL…). CC-BY exige crédito; **evita CC-BY-NC** (no comercial) y cualquier cosa sin licencia clara.
2. Agrega su crédito en `i18n/textos.csv` (claves `CREDITOS_*`) y en `scenes/ui/credits.gd`.
3. Agrégalo a esta tabla con su enlace.
