# CHANGELOG — Oxígeno

## [0.3.0] — 2026-11-30

### Agregado
- `verificar.py`: recibe varios números y, para cada uno, dice si es de Personal y si tiene perfil en el PCRF.
  - Usa una sesión por equipo.
  - Muestra solo los últimos 3 dígitos del número y no muestra el IMSI.
  - Opciones `--sitio fra` y `--sin-upcf`.
- `verificar.py --formatos`: prueba `LST PSRV` en el UPCF con 4 identificadores: número con 595, sin 595, con 0 adelante e IMSI.
- `consulta.py --consulta mmeinfo`: `LST MMEINFO` (la `getMme` del código viejo, que no se usaba).
- 2 pruebas nuevas. Ahora son 23.

### Verificado en el equipo real (desde `FDO-OXIGENO-APP`)
- `--todas` en `udm-car` y `udm-fra`:
  - 14 de 14 comandos OK en cada sitio.
  - El texto del `RETCODE` es el que compara `hss.py` en todos.
  - Tiempo total: 135 ms en CAR y 351 ms en FRA.
- Una línea que no es de Personal responde así:
  - `3001` en `TERMSTATE`, `SGSNNUM`, `SUB` y `DYNSUB`.
  - `3810` en `EPS` y `VOLTETAG`.
  - `3007` en `OPTGPRS`.
  - `12302` en el UPCF.
- 🔴 UPCF: `12302` para todas las líneas de Personal probadas (3 líneas), con los 4 formatos de identificador. El formato no es la causa.
- 🔴 Ubicación: `TERMSTATE` (`OnHLR = 0`), `SGSNNUM` y `MMEHOST` vuelven vacíos incluso con una línea activa en 4G. El UDM no muestra dónde está registrada la línea con estos comandos.

## [0.2.0] — 2026-11-30

### Agregado
- `consulta.py`: los comandos de lectura de las pestañas 1 a 6 de `hss.py`, con los mismos parámetros que el código viejo:
  - `termstate`, `eps`, `voltetag`, `optgprs`, `sgsnnum` y `subdetail`.
  - `apntpl`, `qostpl` y `epsqostpl`, que van por `--tplid`.
- `--todas`: corre todas las consultas del equipo en una sola sesión MML, en el orden del backend viejo.
  - En la pestaña 4 consulta además cada plantilla que trae `OPTGPRS`.
  - Muestra un resumen por comando: `retcode`, mensaje, total y milisegundos.
  - Marca si la línea del `RETCODE` es exactamente la que compara `hss.py`.
  - No trae datos del abonado, salvo con `--detalle` o `--crudo`.
- 5 pruebas nuevas. Ahora son 21.

### No incluido a propósito
- `GET TERMSTATE` con `OnHLR=DEPVLR`, porque hace que el HSS consulte al VLR.
- `LST MMEINFO`, que el código viejo no usa.
- Los comandos de escritura.

## [0.1.1] — 2026-11-27

### Corregido
- `respuesta.py`: une las claves largas que el equipo parte en dos líneas (la clave en una línea y `= valor` en la siguiente), como en `LST DYNSUB`. Antes quedaban como ítems sueltos.

### Agregado
- Fixtures reales con datos reemplazados: `LST DYNSUB` del UDM y `LST PSRV` del UPCF con `RETCODE = 12302`. Ahora son 16 pruebas.

### Verificado en el equipo real
- Login `lared` en el UPCF `10.148.50.89`: OK con el mismo `LGI` que el UDM.
- `LST DYNSUB` en el UDM: OK.
- 🔴 `LST PSRV` en el UPCF: `12302 The subscriber does not exist` para una línea que existe en el UDM. Pendiente de aclarar con Néstor.

## [0.1.0] — 2026-11-27

### Agregado
- `mml.py`: cliente MML con login, logout y lectura hasta `---    END`. Solo acepta comandos `LST`, `DSP` y `GET`.
- `respuesta.py`: convierte la respuesta MML en un diccionario. Maneja secciones, ítems, grupos repetidos y errores.
- `consulta.py`: consulta por consola a UDM y UPCF, con salida JSON o cruda. Las credenciales van por variables de entorno o se piden por teclado.
- 14 pruebas sin red real: parser, validación de números y cliente contra un equipo simulado.

### Verificado en el equipo real (a mano, desde `fdo-oss1`)
- Login del usuario `lared` en el UDM `10.148.48.88`: `RETCODE = 0`.
- `LST SUB` de una línea: su respuesta, con los datos reemplazados, es la que usan las pruebas.
- `consulta.py --equipo udm-car`: login, consulta, JSON y logout OK contra el UDM real.
