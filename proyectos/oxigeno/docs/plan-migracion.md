# Oxígeno: plan de migración

> **Fecha:** 2026-12-03
> **Para:** el equipo que va a migrar Oxígeno al cluster LXD.
> **Base:** el [análisis del backend](analisis-backend-original.md), los [manuales del servidor](servidor-original/README.md), el [inventario de código](servidor-original/inventario-codigo.md) y el prototipo Python 3 que ya corre en `FDO-OXIGENO-APP` ([README del proyecto](../README.md)).

Indicadores: ✅ hecho o confirmado · 🟡 en curso / inferido · 🔴 pendiente o a decidir.

---

## 1. Qué estamos migrando (y la trampa)

La "migración de Oxígeno" se suele pensar como **reemplazar el backend Huawei** (Python 2 → Python 3, equipos viejos → UDM/UPCF). Eso es solo una parte.

El relevamiento del servidor (`10.150.31.80`) mostró que Oxígeno es **un servidor con muchas funciones** que comparten máquina, usuario (`oxigeno`) y bases. El backend Huawei es una de ellas. Migrar bien exige decidir qué pasa con **todas**:

| Grupo | Qué es | Estado de migración |
|---|---|---|
| **Backend Huawei (librería)** | Consultas MML al HSS/UPCC/MSC/MNP | 🟡 Prototipo Python 3 avanzado (lectura UDM/UPCF) |
| **Servicios** | `getHss.py` (ficha 9 pestañas), `getLbs.py` (resumen `:8080`) | 🔴 No migrados |
| **Localizador** | `getProfile.php` + `ugwLocalizar` + `getue.php` (ubicación en vivo) | 🔴 No migrado |
| **Portal web** | Pantallas PHP: localizador, inventario de sitios/celdas, calendario, estadísticas | 🔴 Sin decidir |
| **Colectores** | EIR y SMSC (reciben CDR por socket) | 🔴 Sin decidir |
| **Chequeos de red** | `celdas.full.check`, `core.check`, `outofservice`, `file.discovery` | 🔴 Sin decidir |
| **Tareas de abonado** | MMS (⚠️ escribe en la red), voicemail | 🔴 Sin decidir |
| **Reportes** | Reporte diario del LBS, disparos de SiteSee | 🔴 Sin decidir |

> **Advertencia:** si el proyecto migra solo el backend y apaga el servidor viejo, se caen en silencio el EIR, el SMSC, el inventario de celdas, el MMS, los reportes y los disparos de SiteSee. Ninguno está en el prototipo actual. Esta es la decisión de alcance más importante del plan (ver [sección 8](#8-decisiones-de-alcance)).

---

## 2. Qué ya está hecho

✅ En `proyectos/oxigeno/` hay una librería Python 3 (v0.3.0) que corre en `FDO-OXIGENO-APP`:

| Módulo | Cubre |
|---|---|
| `mml.py` | Cliente MML con **candado de solo lectura** (solo `LST`/`DSP`/`GET`), credenciales por variable de entorno |
| `respuesta.py` | Parser de la respuesta MML a JSON |
| `consulta.py` | Las 6 pestañas de lectura del HSS, ahora contra el **UDM**, más plantillas y `DYNSUB`, y `LST PSRV`/`PQUOTA` del **UPCF** |
| `verificar.py` | "¿Es de Personal? ¿Tiene PCRF?" por lote de líneas |

✅ Verificado contra el equipo real: los **14 comandos de lectura responden OK** en UDM CAR y FRA, y el texto del `RETCODE` coincide con el que esperaba el código viejo.

Esto cubre las **pestañas 1-6** de la ficha técnica (lado UDM). Falta el resto.

---

## 3. Lo que falta en el backend/ficha

Mapeado contra la [verificación del backend (9.8)](analisis-backend-original.md#98-verificación-del-backend-python-desplegado-2026-12-03):

| Pieza | Equipo viejo | Equivalente nuevo | Estado |
|---|---|---|---|
| Pestañas 1-6 (lectura) | HSS | ✅ UDM | 🟡 Hecho en `consulta.py` |
| Pestaña 7 PCRF (`LST PSRV`, `LST PQUOTA`) | UPCC | ✅ UPCF | 🟡 Consulta hecha; **ver `12302`** abajo |
| Pestaña 8 VLR (`DSP USRINF`) | MSC `192.168.200.4`/`204.4:6000` | 🔴 Sin definir | 🔴 No migrado |
| Pestaña 9 MNP (`LST SEMSISDN`) | MNP `192.168.202.20` | 🔴 Sin definir | 🔴 No migrado |
| **Ubicación** (celda) | UGW Telnet + U2020 MML | ✅ U2020 `10.147.10.7:31114` | 🔴 No migrado — **es la pieza clave** |

**Tres nudos técnicos a resolver antes de seguir:**

1. 🔴 **UPCF `12302` para todas las líneas probadas.** El análisis de producción ([9.6](analisis-backend-original.md#96-pruebas-complementarias-2026-12-02)) mostró que solo ~10 % de las líneas tienen perfil en el PCRF, igual que antes del cambio. Es decir, el `12302` **probablemente es normal** (línea sin perfil), no un error. **Acción:** correr `verificar` con una línea que en el localizador muestre `SI - PLAN` para cerrarlo.

2. 🔴 **La ubicación no sale del UDM.** `TERMSTATE`, `SGSNNUM` y `MMEHOST` vuelven vacíos incluso con una línea activa en 4G. El relevamiento explicó por qué: el localizador saca la celda de la **sesión de datos** (`ugwLocalizar` → UGW por Telnet y UDG por U2020 con `DSP SESSIONINFO`), no del HSS/UDM. **Acción:** implementar el camino de ubicación por U2020 (`DSP SESSIONINFO` para `UDGFRA1`/`UDGCAR1`), que es a donde el contenedor **ya llega** ([9.6](analisis-backend-original.md#96-pruebas-complementarias-2026-12-02)).

3. 🔴 **MSC y MNP viejos sin equivalente nuevo definido.** 🔴 Preguntar a Néstor si siguen en servicio y cuáles los reemplazan. Mientras no se defina, las pestañas VLR y MNP quedan fuera del prototipo.

---

## 4. Alcance de red (lo que condiciona todo)

Desde un contenedor de `OVN_1` en el cluster, el alcance a los equipos Huawei está acotado. Confirmado en [9.6](analisis-backend-original.md#96-pruebas-complementarias-2026-12-02) y en la [bitácora de alcance](../../../laboratorio/2026-11-27_alcance-oxigeno-huawei/README.md):

Prueba de alcance TCP desde el contenedor `FDO-OXIGENO-APP` (origen `192.168.0.22`), en solo lectura. Las dos primeras filas son de [9.6](analisis-backend-original.md#96-pruebas-complementarias-2026-12-02); las bases de datos se probaron el **2026-12-03**:

| Destino | Qué es | Cómo se llega | Estado |
|---|---|---|---|
| U2020 `10.147.10.7:31114` | ubicación (UDG) | vía `192.168.0.9` (FDO-GW-OAM) | ✅ Abierto |
| UPCF `10.148.50.89:7776` | PCRF | vía `192.168.0.9` | ✅ Abierto |
| UDM `10.148.48.88`/`37.88:7776` | ficha (pestañas 1-6) | red de gestión de Fernando + regla `ACL-OVN-1` | ✅ Verificado |
| **PostgreSQL `vas` `10.150.48.59:5432`** | sitio/celda y auditoría | vía `192.168.0.6` (salida general) | ❌ **CERRADO/timeout (2026-12-03)** |
| **MySQL viejo `10.150.31.80:3306`** | equipo/IMEI y throughput (`imei`, `calidad`) | vía `192.168.0.6` | ❌ **CERRADO/timeout (2026-12-03)** |
| UGW viejos (`192.168.208.7`, `210.7:23`) | ubicación 2G/3G | salida por defecto | ❌ No llega |

- ✅ **El contenedor ya alcanza el U2020 y el UPCF** (por FDO-GW-OAM). Para la ubicación y el PCRF **no hace falta pedir nada**.
- 🔴 **Faltan las dos conexiones a bases de datos.** Sin ellas, el localizador en el cluster daría la celda (por U2020) y el PCRF, pero **no el nombre del sitio ni lat/lng** (necesita `vas`), **ni el equipo/IMEI ni el throughput** (necesita la MySQL del viejo), y **no registraría la auditoría** (necesita `vas`). Las dos rutean por `192.168.0.6` y se cortan: hay que pedir ruta + regla en `ACL-OVN-1`, igual que para los Huawei, pero hacia `10.150.48.59:5432` y `10.150.31.80:3306`.
  - 🟡 La conexión a la MySQL del viejo (`10.150.31.80:3306`) es una **dependencia temporal**. La alternativa a pedirla es migrar también los datos de IMEI (el colector EIR) al cluster; eso ya excede "migrar solo el localizador".
- 🔴 Los UGW viejos solo se alcanzarían con una ruta por FDO-GW-OAM y una regla en `ACL-OVN-1`. **Antes de pedirlo**, confirmar con Néstor si siguen en servicio o si los UDG los reemplazan (pregunta 9 del análisis).

---

## 5. Datos: qué migra y qué no

Oxígeno guarda datos en dos lugares. El plan tiene que tratarlos distinto:

| Base | Dónde | Contenido | En la migración |
|---|---|---|---|
| PostgreSQL `vas` | `10.150.48.59` (externo) | Usuarios, inventario de sitios y celdas, calendario, auditoría | 🟡 **No está en el servidor**: el cluster se conecta igual que hoy. No se "migra", se reapunta |
| MySQL `imei` | local | IMEI_LAST_EVENT, GSMA_TAC, CDR de EIR | 🔴 Depende de si se migran los colectores |
| MySQL `smsc` | local | CDR y estadísticas de SMSC | 🔴 Ídem |
| MySQL `core` | local | `mmsinfo`, `mmshss` (MMS) | 🔴 Depende de MMS |
| MySQL `reportes` | local | CSV de tráfico 0-30 (11 GB) | 🔴 Origen sin identificar |

> **Punto clave:** la base principal del portal (`vas`) **ya es externa**. Eso simplifica mucho si se decide migrar el portal: no hay que mover datos, solo reapuntar la conexión. Las MySQL locales, en cambio, solo tienen sentido si se migran los procesos que las llenan.

---

## 6. Seguridad: lo que hay que arreglar al migrar

No reproducir los hallazgos del servidor viejo. Detalle en [manual técnico, 5](servidor-original/manual-tecnico.md#5-hallazgos-que-afectan-la-operación). Lo que el reemplazo **debe** corregir:

| Hallazgo viejo | Qué debe hacer el nuevo |
|---|---|
| `getLbs.py :8080`, `getue`, `gethss`, `ugwLocalizar` **sin autenticación** | Todo detrás del login de la web; nada que exponga IMSI/celda sin auth |
| **Inyección SQL** en el login y en varias consultas | Consultas parametrizadas en todo el código |
| **Credenciales en el código** (bases, MML, LDAP, SMPP) y en un `.rar` por Teams | Variables de entorno o secretos; **rotarlas antes de producción** |
| Inyección MML por el número | Validar el número antes de armar el comando (ya lo hace `mml.py`) |
| Funciones de escritura en la red (`SND CANCELC`, `ADD/RMV PSUB`, `deactive pdpcontext`, MMS) | Candado de solo lectura (ya en `mml.py`); cualquier escritura, con aprobación explícita |
| `reportes/` (11 GB) y `phpinfo.php` publicados en el puerto 80 | No publicar datos ni diagnósticos sin control |

✅ El prototipo ya nace bien en esto: candado de solo lectura, sin credenciales en git, número validado.

---

## 7. Fases propuestas

Orden pensado para entregar valor temprano y dejar lo riesgoso para cuando esté decidido.

### Fase 1 — Completar la librería de consulta (en curso)
- Cerrar el `12302` del UPCF con una línea con plan.
- Implementar la **ubicación por U2020** (`DSP SESSIONINFO`), que es a donde el contenedor ya llega. Es lo que desbloquea el localizador.
- Definir con Néstor MSC/MNP nuevos; si siguen, agregar VLR y MNP.
- **Entregable:** la librería responde la ficha completa de una línea en JSON.

### Fase 2 — Servicios y API detrás de auth
- Reescribir `getHss` (ficha 9 pestañas) y `getLbs` (resumen) como una **API con autenticación**, sobre la librería de la Fase 1.
- Resolver cómo consume svatool el nuevo servicio (hoy pega a `getue`/`gethss` sin login).
- **Entregable:** el localizador funciona desde el cluster, con login.

### Fase 3 — Decidir y migrar el resto del servidor
- Con las [decisiones de alcance](#8-decisiones-de-alcance) tomadas: colectores EIR/SMSC, chequeos de celdas, MMS, voicemail, reportes y disparos de SiteSee.
- Cada uno es un mini-proyecto con su propia dependencia (U2020, HSS viejo, otras bases).
- **Entregable:** el servidor viejo puede apagarse sin cortar nada.

### Fase 4 — Portal web
- Decidir: reescribir las pantallas, migrarlas como están, o dejar el portal viejo apuntando a la API nueva.
- La base `vas` ya es externa, así que el portal nuevo se conecta igual.

> **Regla transversal:** nada se apaga en el servidor viejo hasta que su reemplazo esté verificado y alguien confirme que esa función se sigue usando. El [inventario de código](servidor-original/inventario-codigo.md) ya marca qué parece sin uso: candidatos a no migrar.

---

## 8. Decisiones de alcance

> Para resolver con Néstor y el área.

El plan técnico está claro; lo que falta son definiciones de negocio. Sin estas, la Fase 3 no arranca:

| # | Decisión | Por qué importa |
|---|---|---|
| 1 | ¿El proyecto migra **solo el localizador/ficha**, o **todo el servidor**? | Define si EIR, SMSC, celdas, MMS y reportes entran o no |
| 2 | ¿Siguen en servicio **MSC, MNP y UGW viejos**? ¿Qué los reemplaza? | Define VLR, MNP y si hay que pedir ruta a los UGW |
| 3 | ¿La tarea **MMS** debe seguir escribiendo en el HSS y cortando sesiones? | Es escritura en la red cada hora; hoy nadie la audita |
| 4 | ¿Quién consume **`getue`** (la IP única) y los **CSV de `reportes/`**? | Define si se migran o se dan de baja |
| 5 | ¿Qué hacen los **tres disparos de SiteSee** (`10.150.12.173`)? | El proceso real está en otro servidor |
| 6 | ¿Se migra el **portal web** o se deja apuntando a la API nueva? | Define el esfuerzo de la Fase 4 |

---

## 9. Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Migrar solo el backend y apagar el viejo | Se caen EIR, SMSC, celdas, MMS, reportes | Decisión de alcance #1 antes de apagar nada |
| El `RETCODE` del UDM/UPCF cambia una coma | Una pestaña queda vacía sin error (igual que el código viejo) | El prototipo ya reporta `retcode_como_espera_nestor`; no comparar texto exacto en el nuevo |
| La ubicación depende del U2020 y de sesiones de datos abiertas | Sin sesión, no hay celda | Documentado; es el comportamiento actual, no una regresión |
| Credenciales viejas comprometidas (`.rar` por Teams) | Acceso indebido a la red | Rotarlas antes de producción |
| MMS/colectores sin dueño claro | Se migra algo que nadie usa, o se apaga algo que sí | Cruzar con el inventario de "sin uso" y con Néstor |

---

## 10. Próximo paso concreto

1. **Cerrar la Fase 1 técnica:** probar `verificar` con una línea con plan e implementar la ubicación por U2020. Eso no necesita a nadie más.
2. **Pedir las dos conexiones de base** (ver [sección 4](#4-alcance-de-red-lo-que-condiciona-todo)): `FDO-OXIGENO-APP` → `10.150.48.59:5432` (`vas`) y → `10.150.31.80:3306` (MySQL del viejo). Verificado el 2026-12-03 que hoy están cerradas. Sin ellas, la ficha sale incompleta aun con la Fase 1 lista.
3. **Llevar las [decisiones de alcance](#8-decisiones-de-alcance) a Néstor**, en especial la #1 (¿solo ficha o todo el servidor?) y la #2 (MSC/MNP/UGW).
4. Con eso, dimensionar las Fases 3 y 4.
