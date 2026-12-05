# Voicez Nova

**Versión 1.0.2** - Creado por YongllyPM

Voicez Nova es una aplicación de escritorio para Windows que permite convertir conversaciones de texto a audio, asignando diferentes voces SAPI5 a cada personaje. Ideal para crear diálogos, narraciones y contenido multimedia multipersonaje de forma gratuita y 100% local.

## Características

- **Conversaciones multipersonaje**: Escribe `Nombre: texto` y el programa detecta automáticamente los personajes.
- **Asignación de voces**: Selecciona una voz SAPI5 distinta para cada personaje.
- **Vista previa**: Escucha la conversación antes de exportar.
- **Control de velocidad**: Ajusta la velocidad de lectura (-10 a +10).
- **Exportar a audio**: Genera un archivo WAV con todas las voces.
- **Gestión de voces**: Detecta las voces instaladas y te guía para instalar más desde fuentes gratuitas (RHVoice, NaturalVoiceSAPIAdapter, etc.).
- **Sin conexión**: No requiere internet para funcionar (solo para descargar voces).
- **Gratuito**: Completamente libre y sin limitaciones.

## Requisitos

- Windows 10 u 11 (64 bits o 32 bits)
- Al menos una voz SAPI5 instalada (Windows incluye Microsoft David y Zira)

El instalador `.exe` de GitHub Releases ya incluye Python y pywin32; no hace falta instalarlos
por separado. Solo necesitas Python 3.12 si vas a ejecutar el proyecto desde el código fuente.

## Actualizaciones automáticas

- Al abrir la aplicación se comprueba si hay una versión nueva en GitHub Releases (y cada 6 horas mientras siga abierta).
- Si hay una actualización, se muestra la versión, la arquitectura compatible (32/64 bits) y las novedades, con las opciones **Aceptar y actualizar** u **Omitir por ahora**.
- Al aceptar, la descarga y la instalación se hacen solas, con barras de progreso. Solo hay que esperar (Windows puede pedir permiso de administrador).
- Al terminar, cierra Voicez Nova y vuelve a abrirlo para usar la nueva versión.
- El botón de actualizaciones de la cabecera muestra el estado: **Actualizado · vX.Y.Z**, **Comprobando**, **Sin conexión** o **Actualización vX.Y.Z**. Al pulsarlo se abre el centro de actualizaciones con la versión instalada y, si la omitiste antes, la opción de instalarla en ese momento.
- También puedes comprobarlo manualmente desde ese mismo botón con **Buscar de nuevo**.

Para que cada equipo reciba la versión correcta, cada release de GitHub debe incluir los dos instaladores:

```
VoicezNova_Setup_v<version>_x64.exe
VoicezNova_Setup_v<version>_x86.exe
```

## Code signing policy

**Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by [SignPath Foundation](https://signpath.org).**

Voicez Nova se distribuye como ejecutables de Windows. La política del proyecto es firmar todas las
versiones publicadas a partir de la incorporación de la firma de código, con un certificado
proporcionado por SignPath Foundation, compilando siempre desde el código de este repositorio en un
flujo automatizado. Cada solicitud de firma se aprueba manualmente antes de publicar la versión.

Roles del proyecto:

- **Autores y revisores:** [YongllyPM](https://github.com/YongllyPM)
- **Aprobador de firma:** [YongllyPM](https://github.com/YongllyPM)

Política de privacidad: [PRIVACY.md](PRIVACY.md).

## Instalación

1. Descarga el instalador de tu arquitectura desde
   [GitHub Releases](https://github.com/YongllyPM/Voicez-Nova/releases):
   `VoicezNova_Setup_v<versión>_x64.exe` (64 bits) o
   `VoicezNova_Setup_v<versión>_x86.exe` (32 bits).
2. Ejecútalo. Instala la aplicación y crea los accesos directos.
3. Abre **Voicez Nova** desde el escritorio o el menú Inicio.

### Si Windows bloquea la instalación

Windows 11 puede mostrar un aviso de **Control Inteligente de Aplicaciones** (Smart App Control)
o de SmartScreen porque los binarios todavía no están firmados. Para que eso deje de pasar hay que
firmar las compilaciones con un certificado de confianza; en [SIGNING.md](SIGNING.md) están las
opciones (incluida una gratuita para proyectos open source) y cómo hacerlo.

### Instalación desde el código fuente

Si prefieres ejecutar el proyecto sin compilarlo, necesitas Python 3.12 con pywin32:

```
pip install pywin32
python voicez_nova.py
```

También existe `Instalar Voicez Nova.bat`, que instala Python y las dependencias automáticamente,
pero está pensado para desarrollo: descarga y ejecuta binarios, algo que los antivirus suelen marcar
como sospechoso. Para uso normal usa el instalador de Releases.

## Cómo usar

1. Escribe la conversación en el área de texto usando el formato:
```
Pedro: Hola, ¿cómo estás?
María: Bien, ¿y tú?
Pedro: Muy bien, gracias.
```
2. Presiona **"Detectar personajes"**.
3. Asigna una voz a cada personaje desde los menús desplegables.
4. Usa **"Reproducir"** para escuchar la conversación.
5. Ajusta la **velocidad** con el deslizador.
6. Presiona **"Generar audio"** para guardar como WAV.

## Gestión de voces

Presiona el botón **"Gestionar voces"** para:
- Ver las voces SAPI5 instaladas en tu sistema.
- Escuchar una vista previa de cada voz.
- Acceder a fuentes gratuitas para instalar más voces:
  - **RHVoice**: Voces naturales en múltiples idiomas.
  - **NaturalVoiceSAPIAdapter**: Convierte las voces de Microsoft Edge a SAPI5.
  - **Voces de Windows**: Instala desde Configuración de Windows.

## Desinstalación

Ejecuta **`Desinstalar Voicez Nova.bat`** como administrador. Esto eliminará los archivos instalados y los accesos directos, pero conservará Python, las dependencias y las voces instaladas.

## Estructura del proyecto

```
Voicez-Nova/
├── voicez_nova.py              # Aplicación principal
├── ui_theme.py                 # Tema visual y widgets compartidos
├── updater.py                  # Actualizador automático (GitHub Releases)
├── build.py / build.bat        # Compila x64 + x86 e instaladores
├── VoicezNova.iss              # Instalador Inno Setup (64 bits)
├── VoicezNova_x86.iss          # Instalador Inno Setup (32 bits)
├── SIGNING.md                  # Firma de código y Control Inteligente de Aplicaciones
├── PRIVACY.md                  # Política de privacidad
├── LICENSE                     # Licencia MIT
├── Instalar Voicez Nova.bat     # Instalador
├── Desinstalar Voicez Nova.bat  # Desinstalador
├── install.ps1                  # Script de instalación
├── uninstall.ps1                # Script de desinstalación
├── Voicez Nova.bat              # Lanzador
├── logo.ico                      # Icono
└── README.md                    # Este archivo
```

Para publicar una actualización: sube la versión en `updater.py` y en los dos archivos `.iss`, ejecuta `build.bat` y adjunta los dos instaladores generados en `installer\` al mismo release de GitHub.

## Notas

- Los archivos de audio se generan en formato WAV (no MP3).
- La calidad del audio depende de las voces SAPI5 instaladas.
- Para mejores voces en español, se recomienda instalar RHVoice.

## Licencia

Este proyecto se distribuye bajo la **licencia MIT**. Consulta el archivo [LICENSE](LICENSE).

Puedes usar, copiar, modificar, fusionar, publicar, distribuir, sublicenciar y vender copias del
software, incluido su uso comercial, siempre que se conserve el aviso de copyright y el texto de la
licencia. El software se ofrece sin garantías.
