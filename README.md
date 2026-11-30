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
- Python 3.12+ (se instala automáticamente con el instalador)
- pywin32 (se instala automáticamente con el instalador)
- Al menos una voz SAPI5 instalada (Windows incluye Microsoft David y Zira)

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

## Instalación

1. Descarga la carpeta `Voicez-Nova`.
2. Ejecuta **`Instalar Voicez Nova.bat`** como administrador (haz clic derecho > "Ejecutar como administrador").
3. El instalador verificará Python, instalará dependencias y creará un acceso directo en el escritorio.
4. Usa el acceso directo **"Voicez Nova"** para abrir la aplicación.

### Instalación manual (sin el instalador)

Si ya tienes Python y pywin32:

```
cd C:\Users\LENOVO\Desktop\Voicez-Nova
python voicez_nova.py
```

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

- **Uso personal**: Permitido y gratuito.
- **Forks y modificaciones**: Permitidos para uso personal.
- **Comercialización**: Prohibida sin autorización expresa del autor (YongllyPM).
- **Comercialización oficial**: Solo YongllyPM puede comercializar este software.
