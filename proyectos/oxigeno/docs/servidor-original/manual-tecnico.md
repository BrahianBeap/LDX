# Oxígeno original: manual técnico

> **Fecha:** 2026-12-03 · Volver al [índice](README.md) · Mapa general: [arquitectura](arquitectura.md)
> Indicadores: ✅ visto en el código o en la evidencia · 🟡 inferencia razonable · 🔴 pendiente de validar.
> Las rutas sin prefijo son relativas a `/var/www/html/oxigeno/`. Los números de línea corresponden a los archivos desplegados el 2026-12-03.

---

## 1. Cómo está organizado el código

| Patrón | Dónde | Qué significa |
|---|---|---|
| Pantalla | `<nombre>.php` en la raíz del portal | Arma el HTML, valida sesión y permiso, incluye el menú (`header/top.php`) y carga su JS |
| Lógica del navegador | `js/app/personal.<nombre>.js` | Envía `POST` a `ws/…` con un campo `action` y dibuja la respuesta (tablas, mapa, gráficos) |
| Servicio | `ws/<módulo>/<servicio>.php` | Recibe `action`, valida sesión y permiso, consulta la base o la red y responde JSON `{success, message[], …}` |
| Ventana emergente | `popups/<nombre>.php` | Formularios modales que la pantalla incluye |
| Conexiones | `ws/config.<base>.php` | Una por base: `vas`, `cdr`, `sis`, `isva` (MySQL local `imei`), `ota`, `kpi`, `operaciones` |
| Proceso batch | `/home/oxigeno/<área>/*.php` | Lo lanza cron con `php -f`. No tiene salida: se descarta con `&>/dev/null` |

✅ Todo el código propio lleva como autor a Néstor Cardozo, con fechas de 2017 en adelante.

> **Advertencia:** casi todas las consultas SQL se arman **concatenando** lo que llega por `POST` o `GET` (por ejemplo, `ws/checklogin.php:82` y `:279`). Ver [hallazgos](#5-hallazgos-que-afectan-la-operación).

---

## 2. Fichas por módulo

### 2.1 Acceso y usuarios

| Campo | Detalle |
|---|---|
| Propósito | Autenticar al usuario y decidir qué menús y servicios puede usar |
| Entrada | `login.php` → `js/app/personal.login.js` → `ws/checklogin.php`. En cada pantalla: `ws/checkcookie.php` (el localizador usa `ws/checkcookie.blk.lbs.php`) |
| Funciones clave | `checkTppy` (LDAP), `checkLocal` (usuario local), `checkUser` (alta automática), `setSession`, `secured_encrypt` y `secured_decrypt` |
| Datos | Lee y escribe `celdas.user`. Lee `celdas.profile` |
| Dependencias | LDAP `10.129.4.177:3268`, PostgreSQL `vas` y relay SMTP |

**Reglas:**

- ✅ Hay dos formas de entrar: con el usuario del dominio por LDAP (`login_ldap=true`) o con un usuario local, cuya clave se compara con `md5` (`ws/checklogin.php:23-28`).
- ✅ Si el usuario del dominio no existe en `celdas.user`, se lo **crea automáticamente** con `status = 1` y se avisa por correo (`checkUser`, líneas 85-176). 🔴 Los permisos que recibe dependen de los valores por defecto de la tabla, que no se consultó.
- ✅ La sesión se guarda en `$_SESSION["OxigenoSession"]` y en tres cookies: `OxigenoU` (usuario cifrado), `OxigenoP` (**clave cifrada**) y `OxigenoS` (si fue por LDAP). Duran 1 día, o 30 si se marca "recordar" (líneas 226-239).
- ✅ En cada pantalla, `checkcookie.php` rearma la sesión desde las cookies. Si el ingreso fue por LDAP, **no vuelve a validar la clave** (líneas 49-51).
- ✅ Permisos: son columnas de `celdas.user` que el administrador marca en **Configuraciones → Usuario**:

| Columna | Nombre en pantalla (`popups/useredit.php`) | Habilita |
|---|---|---|
| `level` | Perfil | `1` administra usuarios; `> 2` ("otras gerencias") se redirige siempre al calendario |
| `localizador` | Localizador | Menú Localizador y `ws/lbs/getProfile` |
| `lbstracking` | Tracking PS | Botón Tracking |
| `traffic` | Traffic 0-30 DWH | Menú Tráfico PS 0-30 |
| `imeitracking` | IMEI History | Botón IMEI last event |
| `smsonline` | SMSC | Menú SMSC |
| `sitesee` | Sitios y Celdas (Listar/Exportar) | Menús Gestiones y Estadísticas |
| `site` | Sitios (Editar) | Alta, baja y modificación de sitios y proyectos |
| `cell` | Celdas (Editar) | Alta, baja y modificación de celdas |
| `vlr` | Subscribers MSOFTX | Menú Subscribers MSOFTX |
| `task` | Otros | ✅ Se guarda, pero ningún servicio lo consulta |

- ✅ Al guardar un usuario con perfil `2`, se le activa `localizador` siempre. Con perfil `3`, se le quitan todos los accesos especiales (`ws/user/settinguser.php:156-215`).
- ✅ "Olvidé mi clave" (`ws/user/reset.php`) genera una clave nueva y la envía por **SMS** (cliente SMPP en `library/smpp.php`) o por correo. "Registrarse" (`ws/user/register.php:48`) crea el usuario con `status = 0`: queda bloqueado hasta que un administrador lo active.

**Fallas identificables:**

| Síntoma | Causa |
|---|---|
| "Usuario o Password TPPY incorrecto." | El LDAP rechazó la clave |
| "El servidor LDAP no responde." | Sin conexión al directorio |
| "El usuario está bloqueado para ingresar." | `status = 0` |
| Vuelve siempre al calendario | `level > 2` o falta el permiso de esa pantalla |
| "Tu sesión expiró. Presioná F5…" | Venció la cookie o la sesión de PHP |

**Cómo verificar:** ingresar y ver el menú. Cada pantalla abierta queda registrada en `/var/log/oxigeno/access_<fecha>.log` (`setUserInfo`, `ws/checkcookie.php:120-145`).

### 2.2 Localizador del portal

| Campo | Detalle |
|---|---|
| Propósito | Mostrar en el mapa dónde está una línea y su ficha (estado, plan, APN, equipo, restricciones) |
| Entrada | Menú **Herramientas → Localizador** (`lbs.php`) → `js/app/personal.lbs.js` (`localizarMsisdn`, línea 173) → `ws/lbs/getProfile.php` con `action=getProfile` |
| Funciones clave | `getSesionPdp` (471), `getService` (487), `getDevice` (544), `getRestrictions` (708), `getSiteCell` (849), `getCountryOperator` (1531) y `setAudit` (1738) |
| Lee | `ugwLocalizar2026` (HTTP), `getLbs.py :8080`, `celdas.cell`, `celdas.site`, `celdas.country`, MySQL `imei` (`IMEI_LAST_EVENT`, `GSMA_TAC`) y EIR `10.150.30.150:5004` |
| Escribe | `celdas.auditlocalizador` (una fila por consulta) y `/var/log/oxigeno/lbs_<fecha>.log` |
| Permiso | `localizador = 1`, perfil ≤ 2 |

**Recorrido** (`ws/lbs/getProfile.php`):

1. Normaliza el número: `"5959"` + los últimos 8 dígitos (línea 24). El JS acepta de 9 a 12 dígitos, o varios separados por `|` (`personal.lbs.js:50-69`).
2. Pide la sesión de datos a `ugwLocalizar2026` (línea 27). Si la respuesta contiene `CONECTADA`, toma de ahí MCC, MNC, LAC/TAC, celda, IMEI y gateway.
3. **Decisión 4G** (línea 47): si la sesión es 4G, pide al backend la consulta **normal** (`msisdnN`, línea 49). Si no, pide la **forzada** (`msisdnF`, línea 158), que hace que el HSS consulte al VLR.
4. Arma estado (`ON`/`OFF`), plan, LTE, APN, PCRF y cuota, a partir de los campos separados por `|` (líneas 50-87).
5. Busca el equipo con `getDevice`: último IMEI por IMSI en la base `imei` y marca de lista negra en el EIR (`"4,<imei>"` al puerto 5004).
6. **Decisión de ubicación:**
   - MCC `744`: busca sitio y celda en `celdas` (`getSiteCell`).
   - Otro MCC: roaming; busca país y operadora (`getCountryOperator`, que llama a `sva.personaldata.net.py`).
   - Sin MCC, pero con sesión en Argentina (`722`): roaming por sesión de datos (línea 312).
   - Sin nada: "no se encuentra registrada en la red".
7. Registra la consulta con `setAudit` (línea 155 o 447) y responde JSON con `lbs`, `sitesee`, `roaming`, `registrado` y `message`.

**Variantes y errores** que cambian el resultado:

| Mensaje | Cuándo |
|---|---|
| "La línea … no se encuentra registrada en la red." | Sin MCC ni sesión de datos |
| "La línea … no pertenece a Personal PY." | IMSI vacío y la respuesta no trae `ERROR` |
| "Error de red TCP/IP." | El backend devolvió `ERROR` |
| "ESTADO ACTUAL DE …: … EN: \<operadora\>" | Línea portada a otra operadora (MNC 01, 02 o 04) |
| "No tenés permiso para esta acción…" | `localizador ≠ 1` |
| `action=getIccid` | ✅ Está previsto pero vacío (línea 449): no hace nada |

**Cómo verificar:** cada consulta deja una fila en `celdas.auditlocalizador` y una línea en `lbs_<fecha>.log`. Los totales diarios llegan en el [reporte diario](#219-reportes-y-disparos-de-sitesee).

### 2.3 Localizador de LaRed

| Campo | Detalle |
|---|---|
| Propósito | Entregar a svatool la ficha de una línea en **HTML** |
| Entrada | `GET http://<oxigeno>/lared/getue?msisdn=<12 dígitos>` (`lared/getue.php`) |
| Quién lo llama | 🟡 La pantalla `lared/lbs.php` de svatool: el portal enlaza `http://svatool.personal.com.py/lared/lbs.php?user=…` (`header/toplbs.php` y `lbs.php:260`). ✅ El log muestra **una sola IP** de origen |
| Funciones clave | `getSesionPdp` (1107), `getService` (1130), `getDevice` (1153), `getGSMA` (1305), `getSiteCell` (1360), `getOTA` (1401), `getPAIS` (1552) y `getPERMITIDO` (1072) |
| Lee | `ugwLocalizar2025`, `getLbs.py`, `celdas.cell`, `celdas.country`, MySQL `imei` y Oracle OTA |
| Escribe | Nada |
| Permiso | **Ninguno** |

**Reglas:**

- ✅ Valida que `msisdn` tenga 12 caracteres. Si no, responde `ERROR` (líneas 13-19).
- ✅ Usa la misma decisión 4G que el portal: `msisdnN` con sesión 4G (línea 53) o `msisdnF` sin ella (línea 260).
- ✅ `getPERMITIDO` responde si el distrito de la celda tiene cobertura 4G: busca distritos con celdas activas de `ratid = 6`.
- ✅ Arma pestañas: servicio, ubicación, **restricciones en circuito** (falta de saldo, deactive, mora, entrantes, salientes y roaming) y equipo con datos OTA.
- ✅ `getMNP` (línea 1581) consulta el MNP `192.168.202.20`, pero **no se llama**.

**Archivos hermanos en LaRed:**

| Archivo | Qué hace | Uso |
|---|---|---|
| `lared/gethss.php` | Pasa el número al socket `hssServiceOpt.sock` (`getHss.py`) y devuelve las 9 pestañas HTML | ✅ 614 pedidos en el mes |
| `lared/setinfo.php` | Inserta en `lared_history` (MySQL local) usuario, línea y servicio recibidos por GET | 🔴 Sin pedidos en el mes |
| `lared/delpdpradius.php` | A pesar del nombre, **solo lee** la contabilidad RADIUS (`10.150.31.92`) | 🔴 Sin pedidos en el mes |
| `lared/getue_.php`, `getue_2.php` | Copias anteriores (2022 y 2025) | 🔴 Sin uso |

**Cómo verificar:** `puerto-80-access_log` registra `GET /lared/getue … 200`. En el mes hubo 115 respuestas `500`.

### 2.4 Servicio de sesión de datos (`ugwLocalizar`)

| Campo | Detalle |
|---|---|
| Propósito | Decir si una línea tiene una sesión de datos abierta, en qué tecnología y en qué celda |
| Entrada | `GET :2020/ws/lbs/ugwLocalizar2025?msisdn=…` (LaRed) o `…2026` (portal). Ver [9.4](../analisis-backend-original.md#94-de-dónde-sale-la-ubicación) |
| Funciones | `ugwlocation` (Telnet a los UGW), `ugwlocationU2020` (MML `DSP SESSIONINFO` por el U2020 para `UDGFRA1` y `UDGCAR1`) y `multiexplode` |
| Salida | Texto: un resumen HTML de las sesiones, seguido de `\|mcc\|mnc\|lac\|ci\|imei\|gateways` |
| Permiso | **Ninguno** |

- ✅ Recorre en orden UGW FDO, UGW CDE, UDG FRA y UDG CAR (`ugwLocalizar2025.php:42-147`).
- ✅ Si ninguna sesión trafica, devuelve solo el mensaje, sin la parte separada por `|` (línea 190). Las funciones están en las líneas 209 (`ugwlocation`) y 810 (`ugwlocationU2020`).
- ✅ Las versiones 2018 a 2023 y `2025_x` están en disco, pero no las llama nadie. `vUgwLocalizar2019` apunta a una copia en `10.150.12.173`.

**Cómo verificar:** los pedidos `GET /ws/lbs/ugwLocalizar20xx` del log del puerto 2020.

### 2.5 Tracking, historial de IMEI y penitenciarías

| Función | Servicio | Permiso | Fuente | Escribe |
|---|---|---|---|---|
| **Tracking** de una línea entre dos fechas | `ws/lbs/getTracking.php` (`getByPs`, `getByCs`) | `lbstracking` | 🟡 CDR del SIS (`10.150.49.217`, tabla `cdr.substrk`) | `celdas.tracking` (temporal) y `celdas.audittracking` |
| **IMEI last event** por MSISDN o IMEI | `ws/lbs/imeiTracking.php` (`getByImei`, `getByMsisdn`) | `imeitracking` | MySQL `imei` y Oracle `IMEIADMIN` (OTA) | `celdas.auditimeitracking` |
| **Penitenciarías** en el mapa | `ws/lbs/getJail.php` | Sesión | `celdas.jail` | — |
| **Localizar grupo** | `ws/lbs/getProfileGroup.php` | Sesión | `getLbs.py` | `celdas.grouplocalizador` y `celdas.auditlocalizador` |

- ✅ El formulario de tracking ofrece "Packet-Switched", "Circuit-Switched" y "Timing Advance", pero el servicio solo atiende PS y CS. Timing Advance devuelve "Parámetro incorrecto." (`getTracking.php:41-45`).
- 🔴 Localizar grupo (`localizarGroup`, `personal.lbs.js:671`) no tiene un botón visible identificado en `lbs.php`.

### 2.6 Mapa de sitios y encabezado

| Servicio | Qué hace | Uso en el mes |
|---|---|---|
| `ws/lbs/getsitemaps.php` (`getMapsSiteId`) | Devuelve los sitios para pintar en el mapa: por sitio, BSC, RNC, LTE 700/1900 o `SOS` (fuera de servicio). Lee `celdas.site`, `celdas.cell` y `celdas.outofservice` | ✅ 49.682 |
| `ws/header/gettopnav.php` | Contador de sitios fuera de servicio del encabezado. El JS lo pide **cada 60 segundos** en cada pantalla abierta (`personal.header.js:24-26`) | ✅ 204.013 |

🟡 La pantalla del localizador refresca sola los sitios `SOS` (`personal.lbs.js:131-140`). Eso explica gran parte del volumen.

### 2.7 Sitios, celdas y proyectos

| Campo | Detalle |
|---|---|
| Propósito | Inventario de sitios y celdas de la red de acceso (dirección, coordenadas, estructura, tecnologías, azimut, tilt, RRU y RET) |
| Entrada | Menú **Gestiones → Sitio / Celda / Proyecto** → `personal.site.js`, `personal.cell.js`, `personal.project.js` → `ws/sitesee/site.php`, `cell.php`, `project.php` y `getcelldetail.php` |
| Lee y escribe | `celdas.site`, `celdas.cell`, `celdas.project`, `celdas.projectupload`, `celdas.huaweiret`, `celdas.huaweirru` y `celdas.inventoryrru` |
| Externo | U2020 (`setRetU2020`, `setRRU`: lectura de RET y RRU de un sitio), georreferenciación del SIS (`asusisv-jbfarm1…/ubicacion/`), elevación y dirección (`sva.personaldata.net.py`) y censo (`ws/sitesee/censo.php` sobre GeoServer) |
| Permisos | Listar y exportar: `sitesee` o `site`/`cell`. Crear, modificar y borrar: `site` (`ws/sitesee/site.php:1638`, `1797`, `2011`) o `cell` (`ws/sitesee/cell.php:721`, `1308`, `1534`) |

**Acciones** (`action`): `list`, `create`, `update`, `delete`, `getdetail`, `export`, `exportxls`, `exportfrequencychannel`, `fileaudit`, `ret`, `listcellbysiteid`, `listrrubysiteid` (sitio); `create`, `update`, `delete`, `export`, `filerf` (celda); `projectupload` (proyecto, desde una planilla xls o csv).

- ✅ La descarga de planillas RF lee `uploads/rf/<GSM|UMTS|LTE>.xlsx` (`ws/sitesee/cell.php:1599`), generadas por [file.discovery](#216-chequeos-de-celdas-núcleo-y-rf).
- ✅ Las exportaciones quedan en `uploads/export/Sitios_y_Celdas_<usuario>_<fecha>.xlsx`.
- ✅ `_site.php` y `_cell.php` son copias de 2023 sin uso.
- 🟡 Los chequeos automáticos también escriben `site` y `cell`: lo que cargue una persona puede ser modificado por `celdas.full.check.2024.php` si la red reporta otra cosa.

### 2.8 Calendario de TP

| Campo | Detalle |
|---|---|
| Propósito | Agendar trabajos programados (TP) y avisar a las áreas |
| Entrada | Menú **Tareas → Calendario de TP** (`calendar.php`) → `personal.calendar.js` → `ws/calendar/calendar.php` (`list`, `create`, `update`) |
| Escribe | `celdas.calendar`. Además inserta o actualiza `REGISTROS_PROGRAMADOS` en **SIGAT** (Oracle `10.129.5.139`, función `sigat`, línea 676) |
| Envía | Invitación de Outlook (`.ics`) por correo a las listas elegidas (`sendOutlookIcs`, línea 563) |
| Permiso | Cualquier usuario con sesión. Es la pantalla a la que se redirige a todos |

- ✅ El formulario (`popups/calendaradd.php`) pide etiqueta, título, inicio, fin, modalidad (en sitio, remoto o en la vía pública), descripción, servicio afectado, impacto, responsable, listas a notificar (Dirección Tecnología, CSR PY, CORE y SVA, Calidad Técnica, Analistas A&T, Ingeniería PY, Infraestructura PY) y recordatorio.
- 🔴 Las direcciones reales de cada lista y si SIGAT recibe todos los eventos.

### 2.9 Estadísticas

| Pantalla (menú) | Archivo | Servicio | Fuente | Permiso |
|---|---|---|---|---|
| Charging Gateway | `index.php` | `ws/ps/getpsanalytics.php`, `psanalytics.php`, `getpsanalyticsdetail.php`, `getpsanalyticslabel.php` | PostgreSQL `cdr` (`cdr_lotv_*`, `cdr_losd_*`, `cdr_rg`, `cdr_si`) y plantillas en `celdas.pslabel` | `sitesee` |
| DPI Histórico | `dpi.php` | `ws/ps/getdpianalytics.php` y `ws/ps/mau.php` | `celdas.report_dpi*`, `report_subscriber*` y `report_rat`. La lista MAU la cargan administradores (`level = 1`) | `sitesee` |
| SiteSee | `sitesee.php` | `ws/sitesee/getsitedetail.php` (`sitestatistic`) | `celdas.statistics` y tablas de infraestructura | `sitesee` |
| Core Network | `core.php` | `ws/core/getchart.php` y `getcoreanalyticslabel.php` | `celdas.resource` (licencias y uso, cargado por `core.check.2024.php`) | `sitesee` |

- ✅ Uso en el mes: Core Network 79 pedidos. Charging Gateway, DPI y SiteSee no tuvieron pedidos.
- 🟡 `reporting/traffic_dpi_subscribers.php` carga `celdas.report_subscriber_gb_heavy`, pero no está en cron. 🔴 Quién alimenta las tablas `report_*`.

### 2.10 Sitio fuera de servicio

| Campo | Detalle |
|---|---|
| Entrada | **Herramientas → Sitio Fuera de Servicio** (`sitemonitor.php`) → `personal.sitemonitor.js` → `ws/sitemonitor/getoutofservice.php` (`getchart`, `getstatus`) |
| Lee | `celdas.outofservice` y `celdas.site` |
| Quién alimenta | `celdas/celdas.outofservice.php`, cada 10 minutos (alarmas del U2020 y CDR de `10.150.31.68` y `.69`) |
| Permiso | `sitesee` |

### 2.11 SMSC (consulta web)

| Campo | Detalle |
|---|---|
| Entrada | **Herramientas → SMSC** (`sms.php`) → `personal.sms.js` → `ws/sms/smsc.php` (`list`) |
| Lee | MySQL local `smsc`: tablas por fecha que llena el [colector SMSC](#215-colector-smsc) |
| Permiso | `smsonline` |
| Uso | ✅ 276 pedidos en el mes |

### 2.12 Tráfico PS 0-30

| Campo | Detalle |
|---|---|
| Entrada | **Herramientas → Tráfico PS 0-30** (`traffic.php`) → `personal.traffic.js` → `ws/traffic/dwh.php` (`list`, `export`, `trafficupload`) y `ws/traffic/chart.php` |
| Lee y escribe | MySQL local `imei`: `TRAFFIC_LAST`, `TRAFFIC_UPLOAD`, `IMEI_LAST_EVENT` y `GSMA_TAC` |
| Permiso | `traffic` |
| Uso | 🔴 Sin pedidos en el mes |

- 🔴 `/var/www/html/reportes/` tiene 113 archivos CSV (`DATOS-0-30_*`, 11 GB, el último del 11/11/2026). La carpeta tiene permisos `777` y está publicada en el puerto 80. No se encontró el código que los genera.

### 2.13 Subscribers MSOFTX (VLR) y puerto 2021

| Campo | Detalle |
|---|---|
| Entrada | **Tareas → Subscribers MSOFTX** (`vlr.php`) → `personal.vlr.js` → `ws/vlr/getFtp.php` (`getFtp`) |
| Qué hace | Entra por MML a los MSC ASU y CDE (`192.168.200.4` y `.204.4`, puerto 6000), ejecuta `EXP USRINF` (exporta los abonados del VLR) y baja los archivos por FTPS (990) |
| Escribe | `MSC_VLR` (MySQL) y archivos para descargar |
| Permiso | `vlr` |
| Puerto 2021 | `/var/www/html/vlr/` es un explorador de archivos (`index.php`, `scan.php`) sobre `vlr/Duplicados/MSC` y `vlr/Duplicados/USN`. `vlr.php` lo enlaza |

- ✅ `vlr/Duplicados` tiene 144 archivos. Los últimos son del **15/07/2026**, tanto en `MSC` como en `USN`.
- 🔴 No se encontró en este servidor quién genera los archivos de `USN`, ni quién generó los de julio. El portal no registra pedidos a `/vlr` en el mes, y el 2021 solo recibe escaneos.
- ⚠️ `EXP USRINF` es una exportación masiva del VLR: se dispara a pedido del usuario.

### 2.14 Colector EIR y base de IMEI

| Campo | Detalle |
|---|---|
| Propósito | Saber qué equipo (IMEI) usó cada línea y cuándo |
| Disparo | cron `*/5` → `spatch/eir/up all` → mantiene vivos `eir.php eir001` y `eir002`. cron `0 3,9-23` → `spatch/eir/imei.php` |
| `eir.php` | Lee `table_control` (IP, puerto, tabla e índice) de la base `imei`, abre un socket a la plataforma (predeterminada `10.150.30.150:5002`), envía `0,<fecha del último dato>` y escribe cada línea de CDR en `<tabla>_<fecha>_<n>`. Descarta las líneas de LTE (`mnc005`/`3gpp`). Si se corta, avisa por correo |
| `imei.php` (`validar`) | **Si no hay eventos del día anterior** (03:00): compacta `eir002` y `eir001`, asigna línea, arma `IMEI_LAST_EVENT_NEW`, consulta el HSS (`hssImsi`), arma el histórico y depura. **Si ya hay** (resto del día): precompacta lo de hoy y reintenta el HSS |
| Externo | HSS viejo `192.168.201.20` (`GET TERMSTATE` por IMSI, solo lectura, línea 1410), Oracle OTA (`ota`) y Oracle de contratos (`camaleon`, `10.150.31.79` y `10.150.31.215`) |
| Escribe | `IMEI_LAST_EVENT`, `IMEI_EVENT_HISTORY`, `tmp_imei_01` a `04` y `table_control` |
| Lo leen | Localizador (portal y LaRed), IMEI last event y Tráfico PS 0-30 |

**Cómo verificar:** `ps -ef | grep eir.php` (deben verse 2 procesos) y la fecha de modificación de `/var/lib/mysql/imei`.

### 2.15 Colector SMSC

| Campo | Detalle |
|---|---|
| Disparo | cron `*/5` → `spatch/sms/up all` (5 procesos `sms.php sms001…005`); `0 15,21` → `spatch/sms/stop all`; `0 2` → `spatch/sms/smsc.php` |
| `sms.php` | Igual que `eir.php`, con la base `smsc` (predeterminada `10.150.30.17`) |
| `smsc.php` (`main`) | Por cada plataforma activa: `compactar`, `depurar`, `reiniciar`, `borrar`, `estadisticaStatus` y `estadisticaDelay`, con pausas de 5 s. Envía "SMSC - Oxigeno" por correo |
| Escribe | Tablas por fecha, `statistics_status`, `statistics_delay` y `table_control` |
| Lo lee | La pantalla [SMSC](#211-smsc-consulta-web) |

🟡 El corte de las 15:00 y las 21:00 fuerza la reconexión: el watchdog relanza los procesos en menos de 5 minutos.

### 2.16 Chequeos de celdas, núcleo y RF

| Script (cron) | Qué hace | Escribe en `vas` (`celdas.*`) |
|---|---|---|
| `celdas.full.check.2024.php` (03:03, 12:03, 18:03, 21:03) | Lista los elementos de red en el U2020, trae celdas 2G/3G/4G, TAI/LAI, RET, RRU y llamadas de emergencia. Da de alta sitios y celdas nuevos, actualiza los existentes y calcula estadísticas y distancias. Avisa por correo y SMS | `site`, `cell`, `node`, `networkelement`, `huawei*`, `parameter*`, `lac`, `statisticsdelta`, `sitedistance` e `inventoryrru` |
| `core.check.2024.php` (minuto 20) | Licencias y uso de USN, UGW, CGW, DGW, ATCA y HSS por el U2020 | `resource` y `generalparameters` |
| `celdas.outofservice.php` (cada 10 min) | Celdas caídas según el U2020 y los CDR | `outofservice`, `huaweioutofservice` y `node` |
| `file.discovery.php` (02:00) | Borra y regenera `uploads/rf/GSM.xlsx`, `UMTS.xlsx` y `LTE.xlsx` | — (solo lee) |

- ✅ `generalparameters` funciona como semáforo: cada script marca su estado (por ejemplo, `statusoutofservice` en `ON`, `OFF` o `WAIT`) para no pisarse con otro.
- ✅ Copias en disco sin cron: `celdas.full.check.php`, `_06-10-2023`, `_multibeam`, `borrar_agosto_core.check.2024.php`, `ret.discovery*.php`, `celdas.rru.php`, `celdas.ret.antenna.php` y `____pdo_test.php`.
- `celdas/txt.txt` (3 MB, 15/03/2026): 🔴 archivo generado, sin uso identificado.

**Cómo verificar:** el log `celdas/log/cell.full_<fecha>-<hora>.log` y la fecha de las planillas en `uploads/rf/`.

### 2.17 MMS

| Campo | Detalle |
|---|---|
| Disparo | cron `15 * * * *` → `tools/mms.php` |
| Recorrido | Login en el U2020 → `getMmsCGW` (`DSP SMUSERINFO:APN="mms"` en los CGW, carga `mmsinfo`) → `setMmsHSS` → `getMmsDGW` |
| `setMmsHSS` | ⚠️ **Escribe en el HSS viejo** `192.168.201.20`: `MOD OPTGPRS: …, PROV=MODPDPCNTX, APNTPLID=0, DEFAULTCFGFLAG=TRUE` por cada línea con sesión MMS (línea 272) |
| `getMmsDGW` | ⚠️ **Corta sesiones**: `DEA SESSION:DEATYPE=MSISDN,…,APN="mms"` en los DGW para las líneas marcadas (línea 427) |
| Escribe | MySQL `core`: `mmsinfo` y `mmshss` (campos `isdefault`, `isapn0`, `total` y `pdpdea`) |

> **Advertencia:** a diferencia del resto de los procesos, MMS **modifica abonados y corta sesiones en la red cada hora**, sin registro fuera de la tabla `mmshss`. 🔴 Confirmar con Core y SVA si es intencional y si debe migrarse.

### 2.18 Voicemail

| Campo | Detalle |
|---|---|
| Disparo | cron `0 9 * * *` → `tools/voicemail.php` |
| Qué hace | Lee estadísticas del día anterior de la plataforma de voicemail (PostgreSQL `10.150.30.74`: `vm_message`, `vm_user`, notificaciones) y las guarda en la MySQL `voicemail` de `10.150.12.173` (`notificacion`, `mensaje`, `casilla`). Arma un resumen de 7 días por correo |
| Entrega | ✅ El correo no tiene destinatarios activos: todos los `addAddress` están comentados |

### 2.19 Reportes y disparos de SiteSee

| Reporte | Disparo local | Dónde se procesa | Entrega |
|---|---|---|---|
| Reporte diario del localizador | cron 09:00 → `curl :2020/reporting/dailyreport.php` | ✅ **Local**: `summary` recalcula `celdas.dailyreport` desde `auditlocalizador`; `sendMailSummaryHL` envía "Localizador - Reporte Diario" | Correo a 2 direcciones. El envío por usuario está comentado |
| `PGceldas.php` | cron 09:00 → `curl http://10.150.12.173/SiteSee/reporting/PGceldas.php` | **Remoto**: el límite es la petición HTTP. Oxígeno descarta la respuesta | 🔴 Desconocida |
| `cdr.svakpi.cellsite.php` | cron 03:00 | Remoto | 🔴 Desconocida |
| `cdr.svakpi.dpi.php` | cron 07:00, día 3 de cada mes | Remoto | 🔴 Desconocida |

**Otros reportes en `reporting/` sin cron:** `asueir.php` y `asueir_kml.php` (IMEI con Oracle), `msc_export.php` (exportación del MSC), `traffic_last*.php` (2018), `IMS.php` (marca VoLTE en `GSMA_TAC`), `traffic_dpi_subscribers.php` y `testmail.php`. 🔴 Uso sin confirmar.

### 2.20 Backend Huawei

Ver el [análisis del backend](../analisis-backend-original.md), secciones 2 a 4 y 9. En esta arquitectura:

- ✅ `getLbs.py :8080` lo consumen `getProfile.php`, `getProfileGroup.php`, `lared/getue.php`, `graylist_v3.php` y las herramientas `celda.frecuente.php`, `ens.apn.php` y `pcrf.cuota.php`.
- ✅ `getHss.py` (socket) lo consume `lared/gethss.php`.

### 2.21 Aplicaciones heredadas y sueltas

| Aplicación | Ruta | Qué hace | Evidencia |
|---|---|---|---|
| Estadísticas SMS | `/var/www/html/estadisticas/` | Pantallas de 2011–2015 de tráfico y eficiencia del SMSC con xajax. Usa `includes/conexion_db.php` | 🟡 11 pedidos en el mes; los archivos `__` son copias |
| SMS silencioso | `/var/www/html/sms/silencioso.php` | `GET ?msisdn=` (12 dígitos) → **envía un SMS** vacío de tipo MWI-OFF por SMPP (`10.150.30.18:5016`) a ese número. Sin autenticación | 🔴 Sin pedidos en el mes; modificado el 29/09/2026 |
| Graylist | `/var/www/html/graylist_v3.php` | Consulta el IMSI con `msisdnF` (fuerza la localización) y envía SMS por SMPP | 🔴 Sin pedidos; su cron está comentado |
| FTTH | `ftth.php`, `ws/ftth/*`, `/home/oxigeno/ftth/huawei/status.php` | Gráficos de OLT desde PostgreSQL `ftth` (`10.129.4.135`). `status.php` escribe `ftth.olt` | 🔴 Sin menú, sin pedidos y sin cron (`start_status` no está programado) |
| FTTH monitor | `ftthmonitor.php` | Carga `personal.ftthmonitor.js`, **que no existe** | ✅ Pantalla rota |
| Mantenimiento | `maintenance.php` | Tipos de mantenimiento y lista MAU | 🔴 Sin menú ni pedidos |
| Cobertura | `cobertura/`, `coberturaV2/`, `coberturaKMZ/` | Mapas públicos de cobertura 2G/3G/4G sobre GeoServer | 🔴 Sin pedidos |
| Explorador `rpm/` | `rpm/iframe-file-browser/` y `phantomjsService.rar` (18 MB) | Explorador de archivos y binario de 2018 | 🔴 Sin uso |
| Varios | `/var/www/html/index.php` (redirige a `:2020/login`), `phpinfo.php`, `test.php`, `exagono.html`, `traffic_.php`, `print.php` | Pruebas y utilidades | `phpinfo.php` expone la configuración de PHP |

### 2.22 Herramientas sin llamador

Archivos en `/home/oxigeno/tools/` que no están en cron ni los llama ningún otro archivo. 🟡 Se corren a mano.

| Archivo | Qué hace | Tipo |
|---|---|---|
| `apn.rmv.php` (27/08/2026) | Recorre `core.apn` y ejecuta `MOD OPTGPRS … PROV=RMVPDPCNTX` en el HSS viejo | ⚠️ **Escritura** en la red |
| `mnp.php` (10/09/2026) | Recorre `core.mnp` y ejecuta `LST SERUATTR` (las variantes `ADD` y `RMV` están comentadas) | Lectura |
| `celda.frecuente.php` (12/08/2026) | Por cada línea de `reportes.subscribers_*`, pide `msisdnC` al 8080 y guarda la celda en `trafico_frontera` | Lectura de red |
| `ens.apn.php`, `pcrf.cuota.php` | Por cada línea, pide `msisdnN` y guarda APN, PCRF y cuota en `subscribers_pcrf_apn` | Lectura de red |

---

## 3. Índice del código propio

| Archivo | Responsabilidad | Lo llama |
|---|---|---|
| `login.php`, `ws/checklogin.php` | Ingreso | Navegador |
| `ws/checkcookie.php`, `ws/checkcookie.blk.lbs.php` | Sesión y permisos | Cada pantalla (`require`) |
| `ws/logout.php` | Cerrar sesión | Menú de usuario |
| `header/top.php`, `header/toplbs.php` | Menú lateral según permisos | Cada pantalla |
| `ws/header/gettopnav.php` | Contador de fuera de servicio | `personal.header.js`, cada 60 s |
| `lbs.php`, `ws/lbs/getProfile.php` | Localizador | Menú; `personal.lbs.js` |
| `ws/lbs/getProfileGroup.php`, `getTracking.php`, `imeiTracking.php`, `getJail.php`, `getsitemaps.php` | Funciones del mapa | `personal.lbs.js`, `personal.maps.lbs.js` |
| `ws/lbs/ugwLocalizar2025.php`, `ugwLocalizar2026.php` | Sesión de datos | `lared/getue.php:1114`, `getProfile.php:473` |
| `ws/lbs/sva.personaldata.net.py/*` | Copia local de servicios de geocodificación | 🔴 El código usa la URL externa, no esta copia |
| `site.php`, `cell.php`, `project.php`, `ws/sitesee/*` | Inventario | Menú Gestiones |
| `calendar.php`, `ws/calendar/calendar.php` | Calendario de TP | Menú Tareas |
| `index.php`, `dpi.php`, `sitesee.php`, `core.php`, `ws/ps/*`, `ws/core/*` | Estadísticas | Menú Estadísticas |
| `sitemonitor.php`, `ws/sitemonitor/getoutofservice.php` | Fuera de servicio | Menú Herramientas |
| `sms.php`, `ws/sms/smsc.php` | Consulta del SMSC | Menú Herramientas |
| `traffic.php`, `ws/traffic/*` | Tráfico PS 0-30 | Menú Herramientas |
| `vlr.php`, `ws/vlr/getFtp.php`, `/var/www/html/vlr/*` | VLR | Menú Tareas |
| `user.php`, `ws/user/*` | Usuarios, clave y tema | Menú Configuraciones y de usuario |
| `reporting/dailyreport.php` | Reporte diario | cron 09:00 |
| `lared/getue.php`, `gethss.php` | LaRed | svatool |
| `spatch/eir/*`, `spatch/sms/*` | Colectores | cron |
| `celdas/celdas.full.check.2024.php`, `core.check.2024.php`, `celdas.outofservice.php`, `file.discovery.php` | Chequeos de red | cron |
| `tools/mms.php`, `tools/voicemail.php` | MMS y voicemail | cron |
| `tools/apn.rmv.php`, `mnp.php`, `celda.frecuente.php`, `ens.apn.php`, `pcrf.cuota.php` | Herramientas | 🔴 Manual |
| `lib/huawei/*` | Backend Python | cron (`up`) |

**Librerías de terceros** (no se revisaron): `library/` (PHPMailer, nusoap, php-excel-reader, phpsec, qqFileUploader), `lib/mail/` (PHPMailer), `sms/lib/` (cliente SMPP), `js/vendors/`, `js/highcharts-10.0.0/` (con ejemplos), `estadisticas/includes/` (jQuery UI y PHPMailer) y `estadisticas/xajax/`.

> **Nota:** `library/` también contiene archivos propios: `discovery.php`, `site.php`, `smpp.php` y `sftp.sh`. 🔴 Solo se confirmó el uso de `smpp.php` (recuperar clave y avisos por SMS).

---

## 4. Datos: quién escribe y quién lee

| Tabla o archivo | Base | Escribe | Lee |
|---|---|---|---|
| `celdas.user`, `celdas.profile` | vas | `ws/checklogin.php`, `ws/user/*` | `ws/checkcookie.php`, `ws/calendar/calendar.php` |
| `celdas.auditlocalizador` | vas | `getProfile.php`, `getProfileGroup.php` | `reporting/dailyreport.php` |
| `celdas.dailyreport` | vas | `dailyreport.php` | `dailyreport.php` |
| `celdas.site`, `celdas.cell` | vas | `celdas.full.check.2024.php` y usuarios (`ws/sitesee/site.php`, `cell.php`) | Localizador, LaRed, mapa, inventario y `file.discovery.php` |
| `celdas.huawei*`, `parameter*`, `node`, `networkelement`, `lac`, `statistics*` | vas | `celdas.full.check.2024.php` | Inventario, SiteSee y `file.discovery.php` |
| `celdas.outofservice`, `huaweioutofservice` | vas | `celdas.outofservice.php` | `gettopnav`, `getsitemaps` y Sitio fuera de servicio |
| `celdas.resource` | vas | `core.check.2024.php` | Core Network |
| `celdas.calendar` | vas | `ws/calendar/calendar.php` | Ídem |
| `REGISTROS_PROGRAMADOS` | SIGAT (Oracle) | `ws/calendar/calendar.php` (`sigat`) | 🔴 SIGAT |
| `celdas.report_*` | vas | `ws/ps/mau.php` (MAU), 🔴 resto desconocido | DPI Histórico |
| `celdas.pslabel`, `corelabel`, `ftthlabel` | vas | Plantillas guardadas por el usuario | Gráficos |
| `table_control` | MySQL imei y smsc | `eir.php`, `sms.php`, `imei.php`, `smsc.php` | Ídem |
| Tablas por fecha (`<plataforma>_<fecha>_<n>`) | MySQL imei y smsc | `eir.php`, `sms.php` | `imei.php`, `smsc.php`, `ws/sms/smsc.php` y `getDevice` |
| `IMEI_LAST_EVENT`, `IMEI_EVENT_HISTORY` | MySQL imei | `imei.php` | Localizador, LaRed y IMEI last event |
| `GSMA_TAC` | MySQL imei | 🔴 Carga manual (`IMS.php` marca VoLTE) | Localizador, LaRed y Tráfico |
| `statistics_status`, `statistics_delay` | MySQL smsc | `smsc.php` | 🔴 Ninguna pantalla actual |
| `mmsinfo`, `mmshss` | MySQL core | `mms.php` | `mms.php` |
| `core.apn`, `core.mnp`, `subscribers_*`, `trafico_frontera` | MySQL core y reportes | `tools/*` | `tools/*` |
| `lared_history` | MySQL lared | `lared/setinfo.php` | 🔴 |
| `uploads/rf/*.xlsx` | Disco | `file.discovery.php` | Pantalla Celda (`filerf`) |
| `uploads/export/*.xlsx` | Disco | Exportaciones de Sitio y Celda | Usuario |
| `/var/log/oxigeno/access_*.log`, `lbs_*.log`, `sitesee_*.log`, `calendar_*.log` | Disco | `checkcookie.php`, `setLogError`, `setLog` | Operación |
| `celdas/log/cell.full_*.log` | Disco | `celdas.full.check.2024.php` | Operación; se borran a los 30 días |

---

## 5. Hallazgos que afectan la operación

| Hallazgo | Riesgo | Evidencia |
|---|---|---|
| `lared/getue`, `gethss`, `ugwLocalizar*` y `sms/silencioso.php` **no piden autenticación** | 🔴 Alto: cualquiera que llegue a los puertos 80 o 2020 puede localizar una línea o enviarle un SMS | Secciones 2.3, 2.4 y 2.21 |
| La tarea MMS modifica abonados en el HSS viejo y corta sesiones cada hora | 🔴 Alto: cambio en la red sin registro | Sección 2.17 |
| La localización 2G/3G usa siempre la consulta **forzada** (`msisdnF`) | Medio: genera actividad hacia el VLR en cada consulta | `getProfile.php:158`, `lared/getue.php:260` |
| Consultas SQL armadas con concatenación, incluso en el login | 🔴 Alto: inyección SQL | `ws/checklogin.php:82`, `:279` |
| La clave del usuario viaja en una cookie cifrada, con las claves de cifrado escritas en el código | Medio | `ws/checkcookie.php:103-118` |
| Credenciales de bases, LDAP, U2020, MML y SMPP escritas en el código | 🔴 Alto | Todos los `config.*.php` y los scripts de `celdas/` y `tools/` |
| `/var/www/html/reportes/` (11 GB de CSV) y `phpinfo.php` publicados en el puerto 80 | Medio a alto, según el contenido | Sección 2.12 |
| Errores de los procesos de cron descartados | Medio: una falla no se ve | Crontab (`&>/dev/null`) |
| El IMEI se marca "(en Blacklist)" cuando el EIR responde `1`, pero el comentario dice `1-BLANCA 2-GRIS 3-NEGRA` | 🔴 Posible marca invertida | `ws/lbs/getProfile.php:565` y `:646` |

---

## 6. Cron: disparo y evidencia

El calendario, el usuario y la última ejecución de cada tarea están en el [inventario 9.7.1](../analisis-backend-original.md#971-tareas-de-la-aplicación-crontab-de-oxigeno). Acá se resume **cómo comprobar** que cada una terminó bien:

| Tarea | Disparo (`/var/log/cron`) | Evidencia de que terminó |
|---|---|---|
| Watchdogs EIR, SMSC y Huawei | Línea `CMD` cada 5 min | `ps`: 2 `eir.php`, 5 `sms.php`, `getLbs.py` y `getHss.py` vivos |
| `imei.php`, `smsc.php`, `mms.php` | Línea `CMD` | Fecha de `/var/lib/mysql/{imei,smsc,core}` posterior al disparo |
| `celdas.full.check.2024.php` | Línea `CMD` | Log `cell.full_<fecha>-<hora>.log` con contenido |
| `file.discovery.php` | Línea `CMD` 02:00 | Fecha de `uploads/rf/*.xlsx` |
| `core.check`, `celdas.outofservice`, `dailyreport`, `voicemail` | Línea `CMD` | 🔴 Solo en la base o el correo de destino: `celdas.resource`, `celdas.outofservice` o `lastupdate` en `celdas.generalparameters` |
| Disparos de SiteSee | Línea `CMD` | 🔴 Solo en `10.150.12.173` |
