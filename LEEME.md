# Envío de Correos y SMS

Programa portátil para enviar correos (desde Outlook) y SMS (desde un celular Android) a los candidatos del proceso de contratación.

## Para quien lo usa

1. Copia **`Envio Correos y SMS.exe`** de la USB al escritorio y ábrelo con doble clic. No necesita instalación.
   - Tarda unos segundos en abrir la primera vez.
   - Si Windows muestra "Windows protegió su PC", da clic en **Más información → Ejecutar de todas formas**.
2. **Configuración** (una sola vez por computadora; se guarda sola):
   - **Correo**: elige *Buzón compartido* y escribe su dirección, o *Mi cuenta de Outlook*. Outlook clásico debe estar abierto.
   - **SMS**: escribe el usuario y la contraseña que muestra la app del celular y presiona **Probar conexión**.
3. **Destinatarios**: en Excel, selecciona las columnas *Nombre*, *Correo* y *Teléfono* (con o sin encabezados), cópialas y pégalas en el recuadro. El orden de las columnas no importa.
   - Las filas con datos incorrectos o repetidos se marcan para revisar. Puedes corregirlas con el lápiz ✎.
   - Elige a quién enviar con las casillas (filtros: *con error*, *SMS sin enviar*, etc.).
4. **Mensaje**: escribe el asunto y el cuerpo del correo y el texto del SMS. Usa `{nombre}` o `{primer_nombre}` para personalizarlos. Puedes adjuntar archivos al correo y guardar plantillas.
5. **Envío**: primero manda una **prueba** a tu correo y a tu celular. Después presiona **Iniciar envío**.
   - Los correos y los SMS se envían al mismo tiempo, cada canal a su propio ritmo.
   - Puedes pausar, reanudar o detener el envío. Si cierras el programa, lo que falte queda como *Pendiente*.
   - **Reintentar solo los que fallaron** reenvía solo a quienes tuvieron error.
   - **Confirmar entregas SMS** le pregunta al celular cuáles SMS ya llegaron.

Las bitácoras (CSV que abre Excel) se guardan en **Documentos › Envio Correos y SMS › Bitacoras**. La lista y los estados de envío se guardan solos, así que al volver a abrir el programa puedes continuar donde te quedaste.

## Preparar el celular (una vez)

1. Usa un chip dedicado con SMS ilimitados en un Android 8 o superior.
2. Instala **SMS Gateway for Android** (Play Store o https://sms-gate.app) y dale permiso de enviar SMS.
3. En la app, activa **Local Server** y presiona **Start**. Anota el usuario y la contraseña que muestra.
4. Quita la optimización de batería para la app y deja el celular conectado al cargador.
5. **Modo cable USB (recomendado)**: activa las *Opciones de desarrollador* (toca 7 veces *Número de compilación*), enciende **Depuración USB**, conecta el cable a la PC y acepta **Permitir siempre**. Este modo funciona aunque la red institucional bloquee la comunicación entre equipos.
6. **Modo Wi-Fi**: conecta la PC y el celular a la misma red y escribe en el programa la IP que muestra la app.

## Ritmo de envío recomendado (ya viene configurado)

| | Pausa entre mensajes | Tandas | Horario |
|---|---|---|---|
| Correo | 2–4 s | 50, con pausa de 30 s | — |
| SMS | 10–20 s (aleatoria) | 100, con pausa de 5 min | 09:00–20:00 |

Con este ritmo, 700 SMS tardan unas 3 horas. El programa avisa si el SMS pasa de 160 caracteres, si lleva acentos o emojis, o si incluye links acortados (bit.ly y similares, que provocan bloqueos).

## Para quien lo mantiene

- Código: `app/main.py` (ventana), `app/core/` (Outlook, SMS, motor de envío, servidor local) y `app/web/` (interfaz).
- Pruebas: `python tests/test_textos.py` y `python tests/test_integracion_sms.py` (usa un celular simulado). `tests/test_cierre_ventana.py` abre la ventana real.
- Compilar: `powershell -ExecutionPolicy Bypass -File compilar.ps1` genera `dist\Envio Correos y SMS.exe`.
- **adb (modo cable USB)**: descarga *SDK Platform-Tools for Windows* de https://developer.android.com/tools/releases/platform-tools y copia `adb.exe`, `AdbWinApi.dll` y `AdbWinUsbApi.dll` a `tools\adb\` antes de compilar. Sin esos archivos, el programa solo funciona en modo Wi-Fi.
- Datos internos (configuración, sesión, adjuntos): `%LOCALAPPDATA%\EnvioCorreosSMS`.
