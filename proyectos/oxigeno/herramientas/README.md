# Herramientas de Oxígeno (servidor original)

Utilidades de **solo lectura** para consultar el servidor Oxígeno original (`10.150.31.80`) sin pasar por el portal web. No forman parte del despliegue: se copian al servidor, se corren a mano y se borran.

> **Regla:** estas herramientas no escriben en ninguna base ni en la red. Si una necesitara escribir, no va acá.

---

## `consulta_audit.php`

Consulta la auditoría del localizador (`celdas.auditlocalizador`, en PostgreSQL `vas` de `10.150.48.59`) por rango de fechas, desde la línea de comandos.

**Por qué existe.** En el código del portal, `auditlocalizador` **solo se escribe** (desde `ws/lbs/getProfile.php` y `getProfileGroup.php`) y **solo la lee** `reporting/dailyreport.php` para el correo diario. No hay ninguna pantalla para explorarla. Esta herramienta cubre ese hueco, en modo consulta.

**Qué respeta:**

- Solo `SELECT` (sin `TRUNCATE`/`INSERT`/`UPDATE`/`DELETE`), parametrizado con `pg_query_params`.
- Solo CLI: si se accede por HTTP corta con 403. **No debe quedar dentro de `/var/www/html`.**
- Reusa la conexión de `ws/config.vas.php`; no lleva credenciales.

**Cómo correrlo** (ver [manual de usuario](../docs/servidor-original/manual-usuario.md) para el contexto):

```bash
# copiar al servidor, fuera del DocumentRoot (el home de alfonzel_opr no existe: usar /tmp)
pscp consulta_audit.php alfonzel_opr@10.150.31.80:/tmp/consulta_audit.php

# correr y, al terminar, borrar
php /tmp/consulta_audit.php [desde] [hasta] [modo] [numero] [user:NOMBRE]
rm -f /tmp/consulta_audit.php
```

| Argumento | Valor | Por defecto |
|---|---|---|
| `desde`, `hasta` | `YYYY-MM-DD` | ayer y hoy |
| modo | `detalle` (incluye MSISDN) · `resumen` (total por usuario) · sin palabra (agregado por celda) | agregado |
| `numero` | un número de línea; filtra por ese MSISDN (se normaliza a `5959`+8). Implica `detalle` | — |
| `user:NOMBRE` | filtra por el usuario que hizo la consulta | — |

Los opcionales van en cualquier orden. Ejemplos:

```bash
php /tmp/consulta_audit.php 2026-12-01 2026-12-03                      # consultas por celda
php /tmp/consulta_audit.php 2026-11-01 2026-12-03 resumen             # total por usuario
php /tmp/consulta_audit.php 2026-11-01 2026-12-03 resumen user:ayalaa # un usuario
php /tmp/consulta_audit.php 2026-01-01 2026-12-03 detalle 595972768056 # quién consultó una línea
```

Si `config.vas.php` no está en la ruta por defecto (`/var/www/html/oxigeno/ws/`), indicarla con `OXI_VAS_CONFIG=/ruta/ws/config.vas.php`.

> **Nota:** `auditlocalizador` es el **registro de consultas del localizador**, no un padrón de líneas. Un número aparece solo si fue localizado en el rango. El modo `detalle` muestra MSISDN (dato de abonado): no sacar esa salida del área.
