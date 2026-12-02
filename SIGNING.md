# Firma de código y Control Inteligente de Aplicaciones

Windows 11 incluye **Control Inteligente de Aplicaciones** (*Smart App Control*), que bloquea
programas que no están firmados con un certificado de una autoridad de confianza o que todavía
no tienen reputación. Voicez Nova, al distribuirse como `.exe` sin firmar, cae en ese bloqueo:

> "Control Inteligente de Aplicaciones bloqueó una aplicación que puede no ser segura".

Esto es lo que hay que saber antes de elegir una solución:

- **No existe lista de excepciones.** No se puede "permitir" Voicez Nova desde la configuración;
  Control Inteligente solo acepta binarios firmados y con buena reputación.
- **Un certificado autofirmado no sirve.** Windows no lo reconoce como editor de confianza y sigue
  bloqueando la aplicación. Solo sirve para pruebas en un equipo donde tú instales el certificado
  como raíz de confianza.
- **La firma debe cubrir todo.** El `.exe` de la aplicación **y** el instalador (y el instalador que
  descarga el actualizador). Si firmas uno solo, el otro seguirá bloqueado.
- **Desactivar Control Inteligente funciona, pero es permanente.** Al desactivarlo, Windows no permite
  volver a activarlo sin restablecer o reinstalar el sistema. Sirve para tu equipo, no para distribuir.

## Opciones para distribuir la aplicación

| Opción | Coste | Disponibilidad | Notas |
| --- | --- | --- | --- |
| **SignPath Foundation** | Gratis | Proyectos open source | Firma con certificado de nivel OV mediante su pipeline. La mejor opción si el proyecto es open source. |
| **Certificado OV** | ~150–300 USD/año | Todo el mundo | Requiere validar identidad y guardar la clave en token USB/HSM. |
| **Azure Artifact Signing** | ~9,99 USD/mes | Organizaciones en EE. UU., Canadá, UE y Reino Unido; particulares solo en EE. UU. y Canadá | Firmado en la nube, sin token físico. |
| **Microsoft Store (MSIX)** | Gratis | Todo el mundo | Microsoft firma el paquete, pero las políticas de la Store no permiten un actualizador propio como el actual. |
| **Certificado EV** | 400+ USD/año | Todo el mundo | Desde 2024 ya no evita SmartScreen al instante; no compensa solo por eso. |

### SignPath Foundation (gratis para proyectos open source)

1. **Licencia OSI obligatoria.** El programa exige una licencia aprobada por OSI (MIT, Apache-2.0,
   GPL…). La licencia actual del proyecto no permite uso comercial, así que probablemente no
   califique: tendrías que decidir si la cambias a una licencia OSI.
2. Solicita el alta en <https://signpath.io> (programa *Foundation*, gratuito para open source).
3. Cuando te acepten, conecta el repositorio de GitHub y firma los binarios en el flujo de
   compilación que ellos generan.

Ventaja: certificado de nivel OV sin coste y sin token físico. Limitación: el proyecto debe ser
realmente open source según OSI.

### Certificado OV

1. Compra el certificado en una CA del programa *Microsoft Trusted Root* (DigiCert, Sectigo,
   GlobalSign, Certum…).
2. Instala el certificado y su clave en el token USB/HSM que entrega la CA.
3. Compila con las variables de entorno de la sección siguiente.

> Certum tiene una tarifa especial para proyectos open source. Si el proyecto es público,
> pregunta por ella antes de comprar una tarifa comercial.

### Reputación: la firma no lo arregla todo el primer día

Aunque el archivo esté firmado por una CA de confianza, Windows puede seguir mostrando avisos
hasta que la aplicación acumule reputación. Para acelerarlo:

- Firma **todas** las versiones con la **misma identidad** (mismo certificado/proyecto).
- Envía el archivo a Microsoft como desarrollador: <https://www.microsoft.com/en-us/wdsi/filesubmission>
  (categoría *Software developer*), indicando que es un falso positivo de Smart App Control.
- Cada compilación nueva cambia el hash: si no está firmada, hay que reenviarla. Con firma
  constante, la reputación del editor se hereda entre versiones.

## Firmar las compilaciones localmente

`build.py` firma automáticamente cuando encuentra configuración. Variables admitidas:

| Variable | Uso |
| --- | --- |
| `VOICEZ_SIGN_PFX` | Ruta al archivo `.pfx` con el certificado y la clave. |
| `VOICEZ_SIGN_PFX_PASSWORD` | Contraseña del `.pfx` (si tiene). |
| `VOICEZ_SIGN_THUMBPRINT` | Huella SHA-1 de un certificado instalado en el almacén de Windows. |
| `VOICEZ_SIGN_SUBJECT` | Nombre del sujeto del certificado instalado (búsqueda por `/n`). |
| `VOICEZ_SIGN_TIMESTAMP` | Servidor de sellado de tiempo (por defecto `http://timestamp.digicert.com`). |

Ejemplo con un `.pfx`:

```powershell
$env:VOICEZ_SIGN_PFX = "C:\ruta\voicez-nova.pfx"
$env:VOICEZ_SIGN_PFX_PASSWORD = "tu-contraseña"
python build.py
```

Ejemplo con un certificado ya instalado en Windows (token USB):

```powershell
$env:VOICEZ_SIGN_THUMBPRINT = "A1B2C3..."
python build.py
```

Requisitos:

- `signtool.exe`, incluido en el **Windows SDK**:
  <https://developer.microsoft.com/windows/downloads/windows-sdk/>
- El `build.py` lo busca en el `PATH` y en `C:\Program Files (x86)\Windows Kits\10\bin\*\x64`.

Qué firma el script, en este orden:

1. `dist\VoicezNova.exe` y `dist_x86\VoicezNova.exe` (antes de crear los instaladores).
2. `installer\VoicezNova_Setup_v<versión>_x64.exe` y `..._x86.exe` (después de Inno Setup).

Si la firma falla, la compilación se detiene para no publicar binarios sin firmar por error.

Puedes comprobar el resultado con:

```powershell
Get-AuthenticodeSignature "installer\VoicezNova_Setup_v1.0.2_x64.exe" | Format-List Status, SignerCertificate
```

Debe aparecer `Status = Valid`.

## Nunca subas el certificado al repositorio

No hagas commit de `.pfx`, `.p12`, contraseñas ni claves privadas. El `.gitignore` ya excluye
esos formatos. Guárdalos en un gestor de secretos o en el almacén del sistema de compilación.

## Sobre el instalador `.bat` antiguo

`Instalar Voicez Nova.bat` → `install.ps1` descarga Python desde python.org, ejecuta el instalador
y hace `pip install pywin32`. Ese comportamiento (descargar y ejecutar binarios) es exactamente lo
que antivirus y SmartScreen marcan como sospechoso. Para usuarios finales usa siempre el instalador
de Inno Setup publicado en GitHub Releases, que ya es autocontenido y no descarga nada.
