# Cerebro: empezá acá

Gracias por bajar Cerebro. Este paquete trae todo: la skill de Alexa, el agente de PC, el panel y el
orbe. No necesitás clonar nada de internet: ya tenés todos los archivos en esta carpeta.

## Qué hay adentro

| Carpeta | Qué es | Dónde se instala |
|---|---|---|
| `lambda/` y `skill-package/` | La skill de Alexa: el código y el modelo de interacción | En la consola de Alexa (gratis, Alexa-hosted) |
| `pc/` | El agente de PC, el panel web, el panel de escritorio y el orbe | En tu computadora con Windows |
| `docs/` | Las guías de instalación y de uso | Para leer |
| `tests/` | Las pruebas automáticas, por si querés tocar el código | Opcional |

## Qué necesitás

- Un Amazon Echo (o la app de Alexa) y una cuenta de Amazon.
- Una cuenta de Google para la clave gratuita de Gemini. No hace falta tarjeta.
- Para el agente, el panel y el orbe: una PC con Windows y Python 3.11 o más nuevo.

La skill funciona sola. El agente de PC es opcional y le suma las "manos": notas, luces, música,
WhatsApp, agenda, mails y tareas.

## Los tres caminos

1. **Solo la skill (20 minutos).** Seguí [docs/INSTALACION.md](docs/INSTALACION.md), pasos 1 a 5.
2. **Skill + agente de PC (30 minutos).** El mismo documento, hasta el paso 6. Después abrí el panel con
   `pc\abrir-panel.bat` y, si querés la bola en pantalla, ejecutá `pc\instalar-orbe.bat`.
3. **Que lo instale Claude Code por vos.** Dale [docs/INSTALAR-CON-CLAUDE.md](docs/INSTALAR-CON-CLAUDE.md).
   Donde ese instructivo dice clonar el repositorio, usá esta carpeta: es lo mismo.

Cómo hablarle, con todos los ejemplos: [docs/USO.md](docs/USO.md). El panel, el panel de escritorio para
una segunda PC y el orbe: [docs/PANEL.md](docs/PANEL.md).

## Tus claves son tuyas

El paquete no trae ninguna clave. Las tuyas (la de Gemini, el enlace con la PC, el token de Telegram)
van en `lambda/config.py` y en `pc/config_pc.json`, que creás vos a partir de las plantillas
`config.example.py` y `config.example.json`. No las compartas ni las subas a ningún lado.

## Licencia

Cerebro se distribuye bajo licencia MIT (ver [LICENSE](LICENSE)): podés usarlo, modificarlo y
adaptarlo a tu casa. La versión de este paquete está en `VERSION.txt`.
