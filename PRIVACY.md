# Política de privacidad de Voicez Nova

**Última actualización:** 5 de diciembre de 2026

Voicez Nova es una aplicación de escritorio para Windows que convierte conversaciones de texto en
audio usando las voces SAPI5 instaladas en el equipo.

## Datos que recopila la aplicación

**Ninguno.** Voicez Nova no tiene cuentas, no incluye telemetría, no usa analítica y no envía el
texto, el audio ni la configuración del usuario a ningún servidor.

## Dónde se procesa la información

- El texto de las conversaciones y el audio generado se procesan **íntegramente en el equipo** del
  usuario.
- Los archivos WAV se guardan únicamente en la ubicación que el usuario elija.
- La configuración (voces asignadas, velocidad, etc.) se guarda localmente en el equipo.

## Comprobación de actualizaciones

La aplicación consulta la API pública de GitHub (`api.github.com`) para saber si existe una versión
nueva. En esa consulta GitHub recibe la dirección IP y los datos técnicos habituales de cualquier
petición HTTPS (por ejemplo, el agente de usuario), pero **no se envía ningún dato del usuario ni
del contenido que esté procesando**. GitHub aplica su propia política de privacidad a esas
peticiones: <https://docs.github.com/site-policy/privacy-policies/github-privacy-statement>.

Si el usuario acepta una actualización, el instalador se descarga desde los GitHub Releases del
proyecto y se ejecuta localmente. La descarga no incluye identificadores del usuario.

## Enlaces a sitios de terceros

El gestor de voces enlaza a sitios externos (RHVoice, NaturalVoiceSAPIAdapter, Balabolka y la
configuración de Windows). Esos sitios tienen sus propias políticas de privacidad; Voicez Nova no
comparte datos con ellos.

## Menores

La aplicación no recopila datos de ningún usuario, incluidos menores.

## Cambios en esta política

Cualquier cambio se publicará en este archivo dentro del repositorio:
<https://github.com/YongllyPM/Voicez-Nova>

## Contacto

Para dudas sobre privacidad, abre un issue en
<https://github.com/YongllyPM/Voicez-Nova/issues>.
