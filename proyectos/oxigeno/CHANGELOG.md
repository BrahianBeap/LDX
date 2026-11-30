# CHANGELOG — Oxígeno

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
