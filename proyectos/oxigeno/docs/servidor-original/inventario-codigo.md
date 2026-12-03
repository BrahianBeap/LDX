# Oxígeno original: inventario de código (catálogo por archivo)

> **Fecha:** 2026-12-03 · Volver al [índice](README.md)
> Complementa los manuales: [arquitectura](arquitectura.md) (vista general), [manual técnico](manual-tecnico.md) (vista por módulo) y este documento (vista **por archivo**).
> Indicadores: ✅ visto · 🟡 inferido · 🔴 pendiente.

Este catálogo lista **cada archivo de código propio** del servidor Oxígeno (`10.150.31.80`), con una fila por archivo. Es la **matriz de trazabilidad**: de dónde se invoca cada uno, qué datos toca y con qué equipos habla. Se armó leyendo el código como texto, en solo lectura, con las credenciales y los números de abonado fuera.

- **273** archivos de código propio catalogados.
- Las **librerías de terceros** (Highcharts, jQuery, PHPMailer, nusoap, cliente SMPP, etc.) solo se listan por carpeta: ver [sección 13](#13-librerías-de-terceros-no-revisadas).
- Los **datos generados** (planillas, CSV, exportaciones, logs) se listan por carpeta: ver [sección 14](#14-datos-generados-no-es-código).

## Cómo leer la tabla

| Columna | Qué contiene |
|---|---|
| **Archivo** | Nombre del archivo. La carpeta está en el título de cada sección |
| **Tipo** | Pantalla, Formulario modal, Servicio, JS de pantalla, Conexión a base, Proceso batch, etc. |
| **Qué hace / de dónde sale** | Sus funciones o las `action` que atiende. En las pantallas, el JS que cargan |
| **Quién lo llama** | El navegador, otro archivo por AJAX, un `require`, cron o svatool. `🔴 sin llamador visto` = no se encontró quién lo usa |
| **Datos** | `W:` lo que escribe (INSERT/UPDATE/DELETE/TRUNCATE) · `R:` lo que lee. Las listas largas van recortadas con `…` |
| **Equipos** | IP de equipos o bases, y entre `[ ]` el tipo de conexión (`new PDO`, `pg_connect`, `fsockopen`, `curl_init`, `PHPMailer`…) |

> **Notas de lectura.** Los números de línea y el detalle de los módulos principales están en el [manual técnico](manual-tecnico.md). Las bases: `celdas.*` está en PostgreSQL `vas` (`10.150.48.59`); las tablas sin esquema (mayúsculas) están en las MySQL locales `imei`, `smsc`, `core` o `reportes`. Un `require en … y N más` indica que el archivo es incluido por esos otros (típico de `config.*.php` y `checkcookie.php`). `R: here` es ruido del extractor (un `heredoc` de SQL), no una tabla.

---

## Catálogo

### 1. Portal — pantallas

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `calendar.php` | Pantalla | Pantalla del portal; carga personal.calendar.js | Navegador (menú) | — | — |
| `cell.php` | Pantalla | Pantalla del portal; carga personal.cell.js | Navegador (menú) | — | — |
| `checklogin.php` | Pantalla | Pantalla del portal; carga personal.checklogin.js | Navegador (menú) | W: INSERT celdas.user<br>R: celdas.user | 10.129.4.177, 10.150.12.130, 10.150.49.100<br>[PHPMailer] |
| `core.php` | Pantalla | Pantalla del portal; carga personal.core.js | Navegador (menú) | — | — |
| `dpi.php` | Pantalla | Pantalla del portal; carga personal.dpi.js | Navegador (menú) | — | — |
| `ftth.php` | Pantalla | Pantalla del portal; carga personal.ftth.js | Navegador (menú) | — | — |
| `ftthmonitor.php` | Pantalla | Pantalla del portal; carga personal.ftthmonitor.js | Navegador (menú) | — | — |
| `lbs.php` | Pantalla | Pantalla del portal; carga personal.lbs.js | Navegador (menú) | — | — |
| `login.php` | Pantalla | Pantalla del portal; carga personal.login.js | Navegador (menú) | — | — |
| `maintenance.php` | Pantalla | Pantalla del portal; carga personal.maintenance.js | Navegador (menú) | — | — |
| `print.php` | Pantalla | Pantalla del portal; carga personal.print.js | Navegador (menú) | R: here | — |
| `project.php` | Pantalla | Pantalla del portal; carga personal.project.js | Navegador (menú) | — | — |
| `site.php` | Pantalla | Pantalla del portal; carga personal.site.js | Navegador (menú) | — | — |
| `sitemonitor.php` | Pantalla | Pantalla del portal; carga personal.sitemonitor.js | Navegador (menú) | — | — |
| `sitesee.php` | Pantalla | Pantalla del portal; carga personal.sitesee.js | Navegador (menú) | — | — |
| `sms.php` | Pantalla | Pantalla del portal; carga personal.sms.js | Navegador (menú) | — | — |
| `traffic.php` | Pantalla | Pantalla del portal; carga personal.traffic.js | Navegador (menú) | — | — |
| `traffic_.php` | Pantalla | Pantalla del portal; carga personal.traffic_.js | Navegador (menú) | — | — |
| `user.php` | Pantalla | Pantalla del portal; carga personal.user.js | Navegador (menú) | — | — |
| `vlr.php` | Pantalla | Pantalla del portal; carga personal.vlr.js | Navegador (menú) | — | — |

### 2. Portal — popups

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `calendaradd.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `calendaredit.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `celladd.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `celldel.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `celledit.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `cellexport.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `coreanalyticsview.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `dpimauadd.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `dpimauedit.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `dpimaulist.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `dpipdf.php` | Formulario modal | — | Incluido por su pantalla | — | 10.150.12.173:8080 |
| `ftthanalyticsview.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `lbsimeitrackinglist.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `lbsimeitrackinglistview.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `lbstrackinglist.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `maintenancetypeadd.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `maintenancetypelist.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `projectadd.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `projectedit.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `projectupload.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `psanalyticsview.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `setting.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `siteadd.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `sitedel.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `siteedit.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `sitemaps.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `sitemonitorviewdown.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `siteseeviewsite.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `siteviewcell.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `siteviewrru.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `trafficchart.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `trafficupload.php` | Formulario modal | — | Incluido por su pantalla | — | — |
| `useredit.php` | Formulario modal | — | Incluido por su pantalla | — | — |

### 3. Portal — servicios ws/

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `calendar.php` | Servicio (JSON/HTML) | eventList, eventCreate, eventUpdate, getTaskSummary, sendOutlookIcs, … · acciones: list, create, update | AJAX desde personal.calendar.js, personal.maintenance.js | W: INSERT celdas.calendar, UPDATE celdas.calendar, INSERT REGISTROS_PROG…<br>R: celdas.calendar, celdas.user | 10.150.12.130, 10.150.49.100, 10.129.2.5, 10.129.5.139<br>[PHPMailer, new PDO] |
| `calendar_.php` | Servicio (JSON/HTML) | eventList, eventCreate, eventUpdate, getTaskSummary, sendOutlookIcs, … · acciones: list, create, update | 🔴 sin llamador visto | W: INSERT celdas.calendar, UPDATE celdas.calendar<br>R: celdas.calendar, celdas.user | 10.150.12.130, 10.129.5.179, 10.129.2.5<br>[PHPMailer] |
| `checkcookie.blk.lbs.php` | Servicio (JSON/HTML) | secured_decrypt, setUserInfo | require en lbs.php | R: celdas.user | — |
| `checkcookie.php` | Servicio (JSON/HTML) | secured_decrypt, setUserInfo | require en calendar.php, cell.php, core.php y 15 más | R: celdas.user | — |
| `checklogin.php` | Servicio (JSON/HTML) | checkTppy, checkUser, setSession, checkLocal, notificar, secured_encr… | AJAX desde personal.login.js | W: INSERT celdas.user<br>R: celdas.user | 10.129.4.177, 10.150.12.130, 10.150.49.100<br>[PHPMailer] |
| `config.cdr.php` | Conexión a base | — | require en abortall.php, getpsanalytics.php, getpsanalytics_tabla_vieja.php y 2 más | — | 10.150.31.69<br>[pg_connect] |
| `config.isva.php` | Conexión a base | — | require en chart.php, dwh.php, getFtp.php y 5 más | — | [new PDO] |
| `config.kpi.php` | Conexión a base | — | 🔴 sin llamador visto | — | 10.150.31.190<br>[pg_connect] |
| `config.operaciones.php` | Conexión a base | — | require en getchart.php, getftthanalyticsdetail.php | — | 10.129.4.135<br>[pg_connect] |
| `config.ota.php` | Conexión a base | — | require en imeiTracking.php | — | 10.129.2.123<br>[new PDO] |
| `config.sis.php` | Conexión a base | — | require en getTracking.php | — | 10.150.49.217, 10.150.48.22<br>[pg_connect] |
| `config.vas.php` | Conexión a base | — | require en _cell.php, _site.php, calendar.php y 36 más | — | 10.150.48.59<br>[pg_connect] |
| `getchart.php` | Servicio (JSON/HTML) | licenseCorePercent, licenseCore, secured_decrypt · acciones: getlabel, 1, 2, 3, 4 | AJAX desde personal.core.js | R: here, celdas.corelabel, inicio, result_x, generate_series, date | — |
| `getcoreanalyticslabel.php` | Servicio (JSON/HTML) | secured_decrypt · acciones: coretemplate, setcoretemplate, delcoretempla… | 🔴 sin llamador visto | W: UPDATE celdas.corelabel, DELETE celdas.corelabel, INSERT celdas.corel…<br>R: here, celdas.corelabel | — |
| `getchart.php` | Servicio (JSON/HTML) | opticalNetworkTerminal, trafficOpticalLineTerminal, temperatureOptica… · acciones: getlabel, 1, 2, 3, 4, 5, 6, 7, 8, 9 | AJAX desde personal.ftth.js | R: here, celdas.ftthlabel, inicio, result_x, generate_series, eventcheck | — |
| `getftthanalyticsdetail.php` | Servicio (JSON/HTML) | acciones: onlyselect | 🔴 sin llamador visto | R: here, ftth.olt | — |
| `getftthanalyticslabel.php` | Servicio (JSON/HTML) | secured_decrypt · acciones: ftthtemplate, setftthtemplate, delftthtempla… | 🔴 sin llamador visto | W: UPDATE celdas.ftthlabel, DELETE celdas.ftthlabel, INSERT celdas.ftthl…<br>R: here, celdas.ftthlabel | — |
| `gettopnav.php` | Servicio (JSON/HTML) | — | AJAX desde personal.header.js | R: celdas.site, celdas.outofservice | — |
| `getJail.php` | Servicio (JSON/HTML) | acciones: getJail | AJAX desde personal.lbs.js, personal.lbs_sin_grupo.js | R: celdas.jail | — |
| `getProfile.php` | Servicio (JSON/HTML) | getSesionPdp, getService, toHours, getDevice, getRestrictions, checkD… · acciones: getProfile, 01, 02, 04, getIccid, GERAN, UTR… | AJAX desde personal.lbs.js, personal.lbs_sin_grupo.js | W: INSERT celdas.auditlocalizador<br>R: information_schema.TABLES, IMEI_LAST_EVENT, GSMA_TAC, celdas.cell, ce… | 10.150.30.150<br>[curl_init, fsockopen, new PDO] |
| `getProfileGroup.php` | Servicio (JSON/HTML) | setTmpTable, getService, getSiteCellTracking, setAudit, setLogError, … · acciones: getProfileGroup, GERAN, UTRAN, EUTRAN | AJAX desde personal.lbs.js | W: DELETE celdas.grouplocalizador, INSERT celdas.grouplocalizador, INSER…<br>R: celdas.grouplocalizador, celdas.site | [curl_init] |
| `getTracking.php` | Servicio (JSON/HTML) | getCdrSis, getSiteCellTracking, getByCs, setLogError, secured_decrypt · acciones: getByPs, getByCs | AJAX desde personal.lbs.js, personal.lbs_sin_grupo.js | W: DELETE celdas.tracking, INSERT celdas.tracking, INSERT celdas.audittr…<br>R: cdr.substrk, celdas.tracking, celdas.site | — |
| `getsitemaps.php` | Servicio (JSON/HTML) | acciones: getMapsSiteId, LTE700, LTE1900, LTE7001900, … | AJAX desde 18012024.personal.maps.lbs.js, personal.maps.lbs.js, personal.maps.lbs_sin_grupo.js | R: celdas.outofservice, celdas.cell, celdas.site | — |
| `getsitemaps_sin_ca.php` | Servicio (JSON/HTML) | acciones: getMapsSiteId, LTE700, LTE1900 | 🔴 sin llamador visto | R: celdas.site, celdas.outofservice | — |
| `imeiTracking.php` | Servicio (JSON/HTML) | getOtaByImei, getOtaByMsisdn, getByImei, getByMsisdn, checkDigitCalcu… · acciones: getByImei, getByMsisdn | AJAX desde personal.lbs.js, personal.lbs_sin_grupo.js | W: INSERT celdas.auditimeitracking<br>R: IMEIADMIN.IMEI_LAST_EVENT, IMEIADMIN.IMEI_EVENT_HISTORY, IMEIADMIN.IM… | — |
| `.htaccess` | Config Apache | — | Apache (reescribe URL a .php) | — | — |
| `country.php` | Servicio (JSON/HTML) | cors | 🔴 sin llamador visto | R: RESOURSE, any | [curl_init] |
| `direction.php` | Servicio (JSON/HTML) | cors | 🔴 sin llamador visto | R: RESOURSE, any | [curl_init] |
| `elevation.php` | Servicio (JSON/HTML) | cors | 🔴 sin llamador visto | R: RESOURSE, any | [curl_init] |
| `mccmnc.php` | Servicio (JSON/HTML) | cors | 🔴 sin llamador visto | R: any | [curl_init] |
| `url.txt` | Nota | — | — | — | — |
| `ugwLocalizar2018.php` | Servicio (JSON/HTML) | ugwlocation, multiexplode | 🔴 sin llamador visto | — | 192.168.208.7, 192.168.210.7<br>[fsockopen] |
| `ugwLocalizar2019.php` | Servicio (JSON/HTML) | ugwlocation, ugwlocationU2000, ugwlocationU2000PorProblemaSocket, mul… | 🔴 sin llamador visto | — | 192.168.208.7, 192.168.210.7, 10.170.17.122, 10.147.5.…<br>[fsockopen, curl_init] |
| `ugwLocalizar2021.php` | Servicio (JSON/HTML) | ugwlocation, ugwlocationU2000, ugwlocationU2000PorProblemaSocket, mul… | 🔴 sin llamador visto | — | 192.168.208.7, 192.168.210.7, 10.170.17.122, 10.147.5.…<br>[fsockopen, curl_init] |
| `ugwLocalizar2023.php` | Servicio (JSON/HTML) | ugwlocation, ugwlocationU2000, ugwlocationU2000PorProblemaSocket, mul… | 🔴 sin llamador visto | — | 192.168.208.7, 192.168.210.7, 10.170.17.122, 10.147.10…<br>[fsockopen, curl_init] |
| `ugwLocalizar2023_oct.php` | Servicio (JSON/HTML) | ugwlocation, ugwlocationU2000, ugwlocationU2000PorProblemaSocket, mul… | 🔴 sin llamador visto | — | 192.168.208.7, 192.168.210.7, 10.170.17.122, 10.147.10…<br>[fsockopen, curl_init] |
| `ugwLocalizar2025.php` | Servicio (JSON/HTML) | ugwlocation, ugwlocationU2000, ugwlocationU2020, ugwlocationU2000PorP… | 🔴 sin llamador visto | — | 192.168.208.7, 192.168.210.7, 10.170.17.122, 10.147.10…<br>[fsockopen, curl_init] |
| `ugwLocalizar2025_x.php` | Servicio (JSON/HTML) | ugwlocation, ugwlocationU2000, ugwlocationU2020, ugwlocationU2000PorP… | 🔴 sin llamador visto | — | 192.168.208.7, 192.168.210.7, 10.170.17.122, 10.147.10…<br>[fsockopen, curl_init] |
| `ugwLocalizar2026.php` | Servicio (JSON/HTML) | ugwlocation, ugwlocationU2000, ugwlocationU2020, ugwlocationU2000PorP… | 🔴 sin llamador visto | — | 192.168.208.7, 192.168.210.7, 10.170.17.122, 10.147.10…<br>[fsockopen, curl_init] |
| `vUgwLocalizar2019.php` | Servicio (JSON/HTML) | ugwlocation, ugwlocationU2000, multiexplode | 🔴 sin llamador visto | — | 192.168.208.7, 192.168.210.7, 10.170.17.122, 10.147.5.…<br>[fsockopen] |
| `logout.php` | Servicio (JSON/HTML) | — | 🔴 sin llamador visto | — | — |
| `abortall.php` | Servicio (JSON/HTML) | — | 🔴 sin llamador visto | R: pg_stat_activity | 10.150.31.68, 10.150.31.80 |
| `checkpsanalyticssession.php` | Servicio (JSON/HTML) | — | 🔴 sin llamador visto | — | — |
| `getdpianalytics.php` | Servicio (JSON/HTML) | ratingGroup, serviceIdentifierCovid, serviceIdentifier, serviceIdenti… · acciones: getchart | AJAX desde personal.dpi.js | R: reportdate, celdas.report_dpi, celdas.report_dpi_covid, celdas.report… | — |
| `getpsanalytics.php` | Servicio (JSON/HTML) | networkUsageTrafficBandwidth, deepPacketInspection, packetDataProtoco… · acciones: getlabel, 1, 2, 3, 4, 5, 6, 7, 8, 9, up_cc08… | AJAX desde personal.index.js | R: here, celdas.pslabel, public.operator, public.country, public.cell, p… | — |
| `getpsanalytics_tabla_vieja.php` | Servicio (JSON/HTML) | networkUsageTrafficBandwidth, deepPacketInspection, packetDataProtoco… · acciones: getlabel, 1, 2, 3, 4, 5, 6, 7, 8, 9, up_cc08… | 🔴 sin llamador visto | R: here, celdas.pslabel, public.operator, public.country, public.cell, p… | — |
| `getpsanalyticsdetail.php` | Servicio (JSON/HTML) | acciones: onlyselect, operatorcountry, departmentopera… | 🔴 sin llamador visto | R: here, public.cdr_node, public.rat, public.country, public.operator, p… | 10.150.60.200, 10.150.31.217 |
| `getpsanalyticslabel.php` | Servicio (JSON/HTML) | secured_decrypt · acciones: pstemplate, setpstemplate, delpstemplate, se… | 🔴 sin llamador visto | W: UPDATE celdas.pslabel, DELETE celdas.pslabel, INSERT celdas.pslabel<br>R: here, celdas.pslabel | — |
| `getpsoutofservice.php` | Servicio (JSON/HTML) | siteOutService · acciones: getchart | 🔴 sin llamador visto | R: cdr_lotv.fecha, public.cdr_lotv, public.cell | — |
| `mau.php` | Servicio (JSON/HTML) | getMauList, setMauList, modMauList, delMauList, _data_last_month_day,… · acciones: create, update, delete, list | AJAX desde personal.dpi.js, personal.maintenance.js | W: DELETE celdas.report_subscriber, INSERT celdas.report_subscriber, UPD…<br>R: here, celdas.report_subscriber, celdas.report_dpi | — |
| `psanalytics.php` | Servicio (JSON/HTML) | setSession, setLabel, secured_decrypt · acciones: create | AJAX desde personal.index.js | W: INSERT celdas.pslabel | — |
| `getoutofservice.php` | Servicio (JSON/HTML) | notServices, impact, getSiteDownList · acciones: getchart, getstatus | 🔴 sin llamador visto | R: tabla_a.inicio, result_x, generate_series, outofservice.eventcheck, c… | — |
| `_cell.php` | Servicio (JSON/HTML) | exportCell, getCell, setCell, modCell, delCell, getFileRf, setLog, se… · acciones: create, update, delete, list, export, filerf… | 🔴 sin llamador visto | W: INSERT celdas.cell, UPDATE celdas.cell, DELETE celdas.cell<br>R: celdas.generalparameters, celdas.cell, buscar, celdas.sector, azix, c… | [curl_init] |
| `_site.php` | Servicio (JSON/HTML) | getSiteSolutionId, exportSite, exportSiteXls, exportFrequencyChannelX… · acciones: create, update, delete, list, listcellbysite… | 🔴 sin llamador visto | W: INSERT celdas.site, UPDATE celdas.site, DELETE celdas.site, TRUNCATE …<br>R: celdas.site, celdas.generalparameters, celdas.cell | 10.147.10.7<br>[curl_init, fsockopen] |
| `cell.php` | Servicio (JSON/HTML) | exportCell, getCell, setCell, modCell, delCell, getFileRf, setLog, se… · acciones: export, create, update, delete, filerf | AJAX desde personal.cell.js, personal.site.js | W: INSERT celdas.cell, UPDATE celdas.cell, DELETE celdas.cell<br>R: celdas.generalparameters, celdas.cell, buscar, celdas.sector, azix, c… | [curl_init] |
| `censo.php` | Servicio (JSON/HTML) | getBoundingBox, cors | 🔴 sin llamador visto | R: any | 107.0.0.0<br>[curl_init] |
| `getcelldetail.php` | Servicio (JSON/HTML) | acciones: onlyselect, nodelac, sectorbandsite, getdeta… | 🔴 sin llamador visto | R: celdas.site, celdas.lac, celdas.band, celdas.sector, celdas.solution,… | — |
| `getsitedetail.php` | Servicio (JSON/HTML) | acciones: onlyselect, getdetail, sitestatistic | 🔴 sin llamador visto | R: celdas.infrastructure, celdas.assembly, celdas.project, celdas.infras… | — |
| `project.php` | Servicio (JSON/HTML) | uploadProjectXls, uploadProjectCsv, getProjectId, getProject, setProj… · acciones: create, update, delete, getdetail, projectup… | AJAX desde personal.project.js | W: DELETE celdas.projectupload, INSERT celdas.projectupload, INSERT celd…<br>R: http, celdas.projectupload, celdas.project | [curl_init] |
| `site.php` | Servicio (JSON/HTML) | getSiteSolutionId, exportSite, exportSiteXls, exportFrequencyChannelX… · acciones: export, exportxls, exportfrequencychannel, c… | AJAX desde personal.cell.js, personal.site.js, personal.sitesee.js | W: INSERT celdas.site, UPDATE celdas.site, DELETE celdas.site, TRUNCATE …<br>R: celdas.site, celdas.generalparameters, celdas.cell, celdas.inventoryr… | 10.147.10.7<br>[curl_init, fsockopen] |
| `.htaccess` | Config Apache | — | Apache (reescribe URL a .php) | — | — |
| `country.php` | Servicio (JSON/HTML) | cors | 🔴 sin llamador visto | R: RESOURSE, any | [curl_init] |
| `direction.php` | Servicio (JSON/HTML) | cors | 🔴 sin llamador visto | R: RESOURSE, any | [curl_init] |
| `elevation.php` | Servicio (JSON/HTML) | cors | 🔴 sin llamador visto | R: RESOURSE, any | [curl_init] |
| `elevation_google_out_api.php` | Servicio (JSON/HTML) | cors | 🔴 sin llamador visto | R: RESOURSE, any | [curl_init] |
| `mccmnc.php` | Servicio (JSON/HTML) | cors | 🔴 sin llamador visto | R: any | [curl_init] |
| `url.txt` | Nota | — | — | — | — |
| `smsc.php` | Servicio (JSON/HTML) | getSms, setLog, secured_decrypt · acciones: list | AJAX desde personal.sms.js | R: information_schema.TABLES | [new PDO] |
| `chart.php` | Servicio (JSON/HTML) | printChart · acciones: getchart | AJAX desde personal.traffic.js | R: IMEI_LAST_EVENT, GSMA_TAC, TRAFFIC_LAST | — |
| `dwh.php` | Servicio (JSON/HTML) | getTraffic, uploadTraffic, setLog, secured_decrypt · acciones: trafficupload, list, export | AJAX desde personal.traffic.js | W: DELETE TRAFFIC_UPLOAD, INSERT TRAFFIC_UPLOAD<br>R: TRAFFIC_LAST, http, TRAFFIC_UPLOAD, IMEI_LAST_EVENT, GSMA_TAC | — |
| `register.php` | Servicio (JSON/HTML) | notificar | AJAX desde personal.login.js | W: INSERT celdas.user<br>R: celdas.user | 10.150.12.130, 10.150.49.100<br>[PHPMailer] |
| `reset.php` | Servicio (JSON/HTML) | resetPassword | AJAX desde personal.login.js | W: UPDATE celdas.user<br>R: celdas.user | 10.131.4.35, 10.150.12.130, 10.150.49.100<br>[PHPMailer] |
| `settheme.php` | Servicio (JSON/HTML) | — | AJAX desde personal.header.js | W: UPDATE celdas.user | — |
| `setting.php` | Servicio (JSON/HTML) | secured_encrypt, secured_decrypt | AJAX desde personal.setting.js | W: UPDATE celdas.user | — |
| `settinguser.php` | Servicio (JSON/HTML) | getUserList, modUserList, delUserList, getUserDetail, abortUserList, … · acciones: getdetail, update, delete, list, abort | AJAX desde personal.user.js | W: UPDATE celdas.user, DELETE celdas.user<br>R: here, celdas.user, celdas.profile, pg_stat_activity | 10.150.31.217 |
| `getFtp.php` | Servicio (JSON/HTML) | getMscExport, getMscFtp, raw_list, formatFile, exportFile, setLog, co… · acciones: getFtp | AJAX desde personal.vlr.js | W: TRUNCATE MSC_VLR<br>R: here, MSC_VLR, any | 192.168.200.4, 192.168.204.4<br>[fsockopen] |
| `getFtp_.php` | Servicio (JSON/HTML) | getMscExport, getMscFtp, raw_list, formatFile, exportFile, setLog, de… · acciones: getFtp | 🔴 sin llamador visto | W: TRUNCATE msoftx<br>R: msc.msoftx, any | 192.168.200.4, 192.168.204.4<br>[new PDO, fsockopen] |

### 4. Portal — js/app

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `18012024.personal.maps.lbs.js` | JS de pantalla | CustomMarker, initMap, getMapsSiteId, openStreetMapLayer, customMapLa… · acciones: 2G, 3G, 4G, 2G3G4G, PY | Cargado por  | W: UPDATE LOCATION | 140.211.167.104 |
| `personal.calendar.js` | JS de pantalla | doSomethingSite, countUp, abandonarTodasLasPeticiones, getCalendar, s… · acciones: create, update, list | Cargado por calendar.php | W: UPDATE if | — |
| `personal.cell.js` | JS de pantalla | getDataTableCell, addCell, getTech, getNode, getSector, editCell, del… · acciones: list, onlyselect, create, nodelac, sectorban… | Cargado por cell.php | — | — |
| `personal.core.js` | JS de pantalla | countUp, doSomethingIndex, setItem, getItem, setNode, getNode, setNam… · acciones: createcoretemplate, getlabel, coretemplate, … | Cargado por core.php | — | — |
| `personal.dpi.js` | JS de pantalla | countUp, abandonarTodasLasPeticiones, hideTooltip, openModalPdf, getS… · acciones: abort, getchart, list, update, delete, create | Cargado por dpi.php | — | — |
| `personal.ftth.js` | JS de pantalla | countUp, doSomethingIndex, setDataSources, getDataSources, setMeasure… · acciones: onlyselect, createftthtemplate, getlabel, ft… | Cargado por ftth.php | — | — |
| `personal.geoserver.js` | JS de pantalla | n, o, t, i | Cargado por geoserver.php | — | — |
| `personal.header.js` | JS de pantalla | doSomethingHeader, getTopNav | Cargado por (todas) | — | — |
| `personal.index.js` | JS de pantalla | countUp, abandonarTodasLasPeticiones, doSomethingIndex, setDataSource… · acciones: abort, onlyselect, create, operatorcountry, … | Cargado por index.php | — | — |
| `personal.lbs.js` | JS de pantalla | doSomethingLbs, printOutOfService, countUp, validarNum, localizarMsis… · acciones: getProfile, getIccid, getJail, getByImei, ge… | Cargado por lbs.php | — | — |
| `personal.lbs_sin_grupo.js` | JS de pantalla | doSomethingLbs, printOutOfService, countUp, validarNum, localizarMsis… · acciones: getProfile, getIccid, getJail, getByImei, ge… | Cargado por lbs_sin_grupo.php | — | — |
| `personal.login.js` | JS de pantalla | acciones: login | Cargado por login.php | — | — |
| `personal.maintenance.js` | JS de pantalla | doSomethingSite, countUp, abandonarTodasLasPeticiones, viewMaintenanc… · acciones: list, create, update | Cargado por maintenance.php | W: UPDATE if | — |
| `personal.maps.lbs.js` | JS de pantalla | CustomMarker, initMap, getMapsSiteId, openStreetMapLayer, customMapLa… · acciones: 2G, 3G, 4G, 2G3G4G, PY | Cargado por  | W: UPDATE LOCATION | 140.211.167.104 |
| `personal.maps.lbs_sin_grupo.js` | JS de pantalla | CustomMarker, initMap, getMapsSiteId, openStreetMapLayer, arcGisLayer… · acciones: 2G, 3G, 4G | Cargado por  | W: UPDATE LOCATION | — |
| `personal.maps.prototype.js` | JS de pantalla | drawArc, drawCircle | Cargado por  | W: UPDATE to<br>R: first, v1, GetPointAtDistance, http | — |
| `personal.project.js` | JS de pantalla | getDataTableProject, addProject, editProject, download, addZero · acciones: list, ws, projectupload, create, getdetail, … | Cargado por project.php | — | — |
| `personal.setting.js` | JS de pantalla | — | Cargado por (todas) | — | — |
| `personal.site.js` | JS de pantalla | getDataTableSite, addSite, editSite, delSite, viewCell, getDataTableS… · acciones: list, onlyselect, create, getdetail, update,… | Cargado por site.php | — | — |
| `personal.sitemonitor.js` | JS de pantalla | doSomethingSite, countUp, abandonarTodasLasPeticiones, getStatisticSi… · acciones: getchart, getstatus | Cargado por sitemonitor.php | — | — |
| `personal.sitesee.js` | JS de pantalla | countUp, hideTooltip, viewCell, getDataTableSiteViewCell, getStatisti… · acciones: listbysolutionid, sitestatistic | Cargado por sitesee.php | — | — |
| `personal.sms.js` | JS de pantalla | getDataTableSms, validarNum · acciones: list | Cargado por sms.php | — | — |
| `personal.traffic.js` | JS de pantalla | getDataTableTraffic, printChart, chartData, download, addZero · acciones: list, ws, trafficupload, getchart | Cargado por traffic.php | — | — |
| `personal.user.js` | JS de pantalla | countUp, abandonarTodasLasPeticiones, viewUserList, getDataTableUserL… · acciones: abort, list, getdetail, update, delete | Cargado por user.php | — | — |
| `personal.vlr.js` | JS de pantalla | hideTooltip, setFileList · acciones: getFtp | Cargado por vlr.php | — | — |

### 5. Portal — cobertura

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `index` | Otro | — | — | — | — |
| `index.php` | Otro | — | — | — | — |
| `__personal.index.js` | JS de pantalla | initMap, openStreetMapLayer, configureAutocomplete, isSecure, isImage… · acciones: 2G, 3G, 4G, 2G3G4G | — | — | — |
| `autocomplete.limiter.js` | JS de pantalla | — | — | — | — |
| `geoserver.js` | JS de pantalla | n, o, t, i | — | — | — |
| `layout.js` | JS de pantalla | resizeInput | — | — | — |
| `geoserver.js` | JS de pantalla | — | — | — | — |
| `layout.js` | JS de pantalla | — | — | — | — |
| `personal.index.js` | JS de pantalla | — | — | — | 8.7.14.28, 8.7.14.57, 8.7.14.51, 8.7.14.4 |
| `personal.index.js` | JS de pantalla | initMap, openStreetMapLayer, customMapLayer, configureAutocomplete, i… · acciones: 2G, 3G, 4G, 2G3G4G | — | — | — |
| `index.php` | Otro | — | — | — | — |
| `acciones.js` | JS de pantalla | initMap, openStreetMapLayer, showCoverage, removeKmlLayer, addZero, g… · acciones: 2G, 3G, 4G | — | — | — |
| `autocomplete.js` | JS de pantalla | configureAutocomplete, setAutoCompleteLimiter, isSecure, isImageSecure | — | — | — |
| `autocomplete.plugin.js` | JS de pantalla | pacSelectFirst, addEventListenerWrapper | — | — | — |
| `layout.js` | JS de pantalla | resizeInput | — | — | — |
| `index.php` | Otro | — | — | — | — |
| `index_rbt.php` | Otro | — | — | — | — |
| `acciones.js` | JS de pantalla | initMap, openStreetMapLayer, configureAutocomplete, isSecure, isImage… · acciones: 2G, 3G, 4G | — | — | — |
| `autocomplete.limiter.js` | JS de pantalla | — | — | — | — |
| `geoserver.js` | JS de pantalla | n, o, t, i | — | — | — |
| `layout.js` | JS de pantalla | resizeInput | — | — | — |
| `acciones.js` | JS de pantalla | — | — | — | 9.6.14.1, 9.6.38.36 |
| `layout.js` | JS de pantalla | — | — | — | — |

### 6. Portal — reporting

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `IMS.php` | Otro | — | — | W: UPDATE GSMA_TAC<br>R: volte, GSMA_TAC | 10.150.12.173, 10.150.31.80<br>[new PDO] |
| `asueir.php` | Otro | validar, compactar2g3g, compactar4g, procesar, verificar, camaleon, c… | — | W: TRUNCATE asueir_, INSERT asueir_, TRUNCATE eirlte_, INSERT eirlte_, D…<br>R: IMEI_LAST_EVENT, information_schema.TABLES, eirlte_, asueir_, lineas_… | 10.150.31.79, 10.150.31.215<br>[new PDO, oci_connect] |
| `asueir_kml.php` | Otro | procesardirecto, procesar, procesarReversa | — | W: DELETE IMEI_LAST_EVENT, UPDATE IMEI_LAST_EVENT<br>R: KML, IMEI_LAST_EVENT | [new PDO] |
| `dailyreport.php` | Otro | summary, sendMailSummary, sendMailSummaryHL | — | W: TRUNCATE celdas.dailyreport, INSERT celdas.dailyreport<br>R: celdas.auditlocalizador, celdas.dailyreport | 10.150.49.100, 10.150.12.130, 10.129.5.179<br>[PHPMailer] |
| `msc_export.php` | Otro | getMscExport, getMscFtp, raw_list, formatFile | — | W: TRUNCATE msoftx | 192.168.200.4, 192.168.204.4<br>[new PDO, fsockopen] |
| `testmail.php` | Otro | — | — | — | 10.150.49.100, 10.150.33.20, 10.129.2.136, 10.150.12.1…<br>[PHPMailer] |
| `traffic_dpi_subscribers.php` | Otro | procesar_inicial | — | W: DELETE celdas.report_subscriber_gb_heavy, INSERT celdas.report_subscr…<br>R: celdas.report_subscriber_gb_heavy | 10.150.31.80<br>[new PDO] |
| `traffic_last.php` | Otro | nuevoMsisdn, procesarTrafico | — | W: INSERT TRAFFIC_LAST, UPDATE TRAFFIC_LAST<br>R: DWH_08_18, TRAFFIC_LAST | 10.150.12.173<br>[new PDO] |
| `traffic_last_2.php` | Otro | procesar_inicial, procesar_11, anteriores_11 | — | W: INSERT TRAFFIC_LAST, INSERT TRAFFIC_LAST_RENAME<br>R: dwh_01_18, dwh_02_18, dwh_03_18, dwh_04_18, dwh_05_18, dwh_06_18, dwh… | 10.150.12.173<br>[new PDO] |
| `traffic_last_dic.php` | Otro | procesar_01, anteriores_01, remover_01 | — | W: INSERT TRAFFIC_LAST_RENAME, DELETE traffic_last_rename<br>R: dwh_08_21, traffic_last, traffic_last_rename, TRAFFIC_LAST | 10.150.12.173<br>[new PDO] |
| `traffic_last_dic_2018.php` | Otro | procesar_inicial, procesar_12, anteriores_12 | — | W: INSERT TRAFFIC_LAST, INSERT TRAFFIC_LAST_RENAME<br>R: dwh_01_18, dwh_02_18, dwh_03_18, dwh_04_18, dwh_05_18, dwh_06_18, dwh… | 10.150.12.173<br>[new PDO] |

### 7. Portal — varios

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `.htaccess` | Config Apache | — | Apache (reescribe URL a .php) | — | — |
| `top.php` | Otro | — | require en calendar.php, cell.php, core.php y 13 más | — | — |
| `toplbs.php` | Otro | — | require en lbs.php | — | — |
| `min.moment.es.js` | Otro | — | — | — | — |
| `script.js` | Otro | goto, generateBreadcrumbs, searchByPath, searchData, render, escapeHT… | — | W: UPDATE the<br>R: scan.php, bytes | — |
| `index.php` | Otro | — | — | — | — |
| `scan.php` | Otro | scan | — | — | — |

### 8. LaRed

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `.htaccess` | Config Apache | — | Apache (reescribe URL a .php) | — | — |
| `delpdpradius.php` | Servicio LaRed | pdpRadiusCC | svatool / HTTP | R: acct | 10.150.31.70, 10.150.31.92<br>[pg_connect] |
| `gethss.php` | Servicio LaRed | gethss | svatool / HTTP | R: server | — |
| `getue.php` | Servicio LaRed | getPERMITIDO, getSesionPdp, getService, getDevice, getGSMA, checkDigi… · acciones: 01, 02, 04 | svatool / HTTP | R: celdas.cell, information_schema.TABLES, IMEI_LAST_EVENT, GSMA_TAC, IM… | 10.150.30.150, 10.129.2.123, 192.168.202.20<br>[curl_init, fsockopen, oci_connect] |
| `getue_.php` | Servicio LaRed | getPERMITIDO, getSesionPdp, getService, getDevice, getGSMA, checkDigi… · acciones: 01, 02, 04 | svatool / HTTP | R: celdas.cell, information_schema.TABLES, IMEI_LAST_EVENT, GSMA_TAC, IM… | 10.150.30.150, 10.129.2.123, 192.168.202.20<br>[curl_init, fsockopen, oci_connect] |
| `getue_2.php` | Servicio LaRed | getPERMITIDO, getSesionPdp, getService, getDevice, getGSMA, checkDigi… · acciones: 01, 02, 04 | svatool / HTTP | R: celdas.cell, information_schema.TABLES, IMEI_LAST_EVENT, GSMA_TAC, IM… | 10.150.30.150, 10.129.2.123, 192.168.202.20<br>[curl_init, fsockopen, oci_connect] |
| `setinfo.php` | Servicio LaRed | — | svatool / HTTP | W: INSERT lared_history | [new PDO] |

### 9. Procesos /home/oxigeno — celdas

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `____pdo_test.php` | Proceso batch | — | 🔴 manual / sin llamador | — | 10.150.31.69<br>[new PDO, pg_connect] |
| `borrar_agosto_core.check.2024.php` | Proceso batch | mainController, validateNode, setLicenseUSN, setLicenseUGW, setLicens… | 🔴 manual / sin llamador | W: UPDATE celdas.generalparameters, DELETE celdas.resource, INSERT celda…<br>R: celdas.resource, CURRENT_TIMESTAMP, celdas.generalparameters, celdas.… | 10.147.10.7, 10.150.48.59, 10.150.49.100, 10.150.12.13…<br>[new PDO, fsockopen, system, PHPMailer] |
| `celdas.full.check.2024.php` | Proceso batch | mainController, mainProcessor, setTaiLaiUSN, setEmergency4GATS, setEm… · acciones: 121, 131, 141, 151, 101, 111, 5580, 3552, 24… | cron 03:03,12,18,21 | W: UPDATE celdas.generalparameters, INSERT celdas.huaweitailai, INSERT c…<br>R: celdas.generalparameters, celdas.networkelement, celdas.site, celdas.… | 10.147.10.7, 10.150.48.59, 10.150.49.100, 10.150.12.13…<br>[new PDO, fsockopen, PHPMailer] |
| `celdas.full.check.php` | Proceso batch | getU2020, getNetworkElement, getLte, getBsc, getRnc, process, process… | 🔴 manual / sin llamador | W: UPDATE celdas.generalparameters, TRUNCATE celdas.huawei, DELETE celda…<br>R: celdas.generalparameters, celdas.node, celdas.huawei, celdas.networke… | 10.150.12.173, 10.147.5.51, 10.147.10.7, 10.150.48.59,…<br>[pg_connect, fsockopen, PHPMailer, curl_init] |
| `celdas.full.check_06-10-2023.php` | Proceso batch | getU2020, getNetworkElement, getLte, getBsc, getRnc, process, process… | 🔴 manual / sin llamador | W: UPDATE celdas.generalparameters, TRUNCATE celdas.huawei, DELETE celda…<br>R: celdas.generalparameters, celdas.node, celdas.huawei, celdas.networke… | 10.150.12.173, 10.147.5.51, 10.147.10.7, 10.150.48.59,…<br>[pg_connect, fsockopen, PHPMailer, curl_init] |
| `celdas.full.check_multibeam.php` | Proceso batch | getU2020, getNetworkElement, getLte, getBsc, getRnc, process, process… | 🔴 manual / sin llamador | W: UPDATE celdas.generalparameters, TRUNCATE celdas.huawei, DELETE celda…<br>R: celdas.generalparameters, celdas.node, celdas.huawei, celdas.networke… | 10.150.12.173, 10.147.5.51, 10.147.10.7, 10.150.48.59,…<br>[pg_connect, fsockopen, PHPMailer, curl_init] |
| `celdas.outofservice.php` | Proceso batch | getU2020, getRnc, getBsc, getLTE, processOldYaNoAnda, setLTEdown, set… | cron */10 | W: UPDATE celdas.generalparameters, TRUNCATE celdas.huaweioutofservice, …<br>R: celdas.generalparameters, celdas.huaweioutofservice, celdas.node, cel… | 10.150.12.173, 10.147.5.51, 10.147.10.7, 10.150.48.59,…<br>[pg_connect, fsockopen] |
| `celdas.ret.antenna.php` | Proceso batch | setRET | 🔴 manual / sin llamador | W: TRUNCATE celdas.huaweiantenna, INSERT celdas.huaweiantenna<br>R: celdas.cell, huaweiantenna | 10.147.10.7, 10.150.48.59<br>[pg_connect, fsockopen] |
| `celdas.rru.php` | Proceso batch | setRRU | 🔴 manual / sin llamador | W: TRUNCATE celdas.huaweirru, INSERT celdas.huaweirru<br>R: celdas.cell | 10.147.10.7, 10.150.48.59<br>[pg_connect, fsockopen] |
| `core.check.2024.php` | Proceso batch | mainController, validateNode, setLicenseUSN, setLicenseUGW, setLicens… | cron :20 | W: UPDATE celdas.generalparameters, DELETE celdas.resource, INSERT celda…<br>R: celdas.resource, CURRENT_TIMESTAMP, celdas.generalparameters, celdas.… | 10.147.10.7, 10.150.48.59, 10.150.49.100, 10.150.12.13…<br>[new PDO, fsockopen, system, PHPMailer] |
| `file.discovery.php` | Proceso batch | discovery, generate2G, generate3G, generate4G, getUrl | cron 02h | R: celdas.cell, RESOURSE | 10.150.48.59<br>[pg_connect, shell_exec, curl_init] |
| `ret.discovery.2021.php` | Proceso batch | setRET, discovery, generate2G, generate3G, generate4G · acciones: 700, L, GUL, UL, 850, G, U, GU, GL, 1900 | 🔴 manual / sin llamador | W: TRUNCATE celdas.huaweiret, UPDATE celdas.cell, INSERT celdas.huaweiret<br>R: celdas.cell | 10.147.5.51, 10.147.10.7, 10.150.48.59<br>[pg_connect, fsockopen, shell_exec] |
| `ret.discovery.2023.php` | Proceso batch | setRET, setRRU, discovery, generate2G, generate3G, generate4G · acciones: 700, L, GUL, UL, 850, G, U, GU, GL, 1900 | 🔴 manual / sin llamador | W: TRUNCATE celdas.huaweiret, UPDATE celdas.cell, INSERT celdas.huaweire…<br>R: celdas.cell, celdas.site, celdas.inventoryrru, celdas.huaweirru | 10.147.5.51, 10.147.10.7, 10.150.48.59<br>[pg_connect, fsockopen, shell_exec] |
| `ret.discovery.php` | Proceso batch | setRET, discovery, generate2G, generate3G, generate4G, getUrl | 🔴 manual / sin llamador | W: TRUNCATE celdas.huaweiret, UPDATE celdas.cell, INSERT celdas.huaweiret<br>R: celdas.cell, RESOURSE | 10.147.5.51, 10.147.10.7, 10.150.48.59<br>[pg_connect, fsockopen, shell_exec, curl_init] |

### 9. Procesos /home/oxigeno — ftth

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `11NBY_A` | Proceso batch | — | 🔴 manual / sin llamador | — | — |
| `all_otl` | Proceso batch | — | 🔴 manual / sin llamador | — | — |
| `start_status` | Proceso batch | — | 🔴 manual / sin llamador | — | — |
| `status.php` | Proceso batch | main, tableCreate, tableInsertStatus, tableUpdateReason, tableUpdateD… | 🔴 manual / sin llamador | W: INSERT ftth., UPDATE ftth.olt, UPDATE ftth.<br>R: ftth.olt, ftth., ftth.subscribers | 10.129.4.135, 1.3.6.1, 011.6.128.1, 1.2.45.1, 1.2.46.1…<br>[new PDO] |

### 9. Procesos /home/oxigeno — lib

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `start` | Proceso batch | — | manual | — | — |
| `stop` | Proceso batch | — | manual | — | — |
| `up` | Proceso batch | — | cron */5 | — | — |

### 9. Procesos /home/oxigeno — spatch

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `all` | Proceso batch | — | 🔴 manual / sin llamador | — | — |
| `eir.php` | Proceso batch | main, eir, tableCreate, tableUpdate, tableInsert, notificarMail, vali… | lanzado por spatch/eir/up | W: UPDATE table_control, INSERT new<br>R: table_control, real | 10.150.30.150, 10.150.49.100, 10.150.12.130, 10.129.5.…<br>[new PDO, fsockopen, PHPMailer] |
| `eir001` | Proceso batch | — | 🔴 manual / sin llamador | — | — |
| `eir002` | Proceso batch | — | 🔴 manual / sin llamador | — | — |
| `imei.php` | Proceso batch | validar, imeiLast, historico, asignarLinea, depurar, compactarImei, p… | cron 03 y 09-23h | W: TRUNCATE IMEI_LAST_EVENT_NEW, INSERT IMEI_LAST_EVENT_NEW, TRUNCATE IM…<br>R: IMEI_LAST_EVENT, tmp_imei_04, IMEI_LAST_EVENT_NEW, IMEI_EVENT_HISTORY… | 192.168.201.20, 10.150.49.100, 10.150.12.130, 10.129.5…<br>[new PDO, shell_exec, fsockopen, PHPMailer, o…] |
| `start` | Proceso batch | — | manual | — | — |
| `stop` | Proceso batch | — | manual | — | — |
| `up` | Proceso batch | — | cron */5 | — | — |
| `all` | Proceso batch | — | 🔴 manual / sin llamador | — | — |
| `sms.php` | Proceso batch | main, sms, tableCreate, tableUpdate, tableInsert, notificarMail | lanzado por spatch/sms/up | W: UPDATE table_control<br>R: table_control | 10.150.30.17, 10.150.49.100, 10.150.12.130, 10.129.5.1…<br>[new PDO, fsockopen, PHPMailer] |
| `sms001` | Proceso batch | — | 🔴 manual / sin llamador | — | — |
| `sms002` | Proceso batch | — | 🔴 manual / sin llamador | — | — |
| `sms003` | Proceso batch | — | 🔴 manual / sin llamador | — | — |
| `sms004` | Proceso batch | — | 🔴 manual / sin llamador | — | — |
| `sms005` | Proceso batch | — | 🔴 manual / sin llamador | — | — |
| `smsc.php` | Proceso batch | main, compactar, depurar, reiniciar, borrar, estadisticaStatus, estad… | cron 02h | W: TRUNCATE TABLE, UPDATE table_control, DELETE statistics_status, INSER…<br>R: table_control, information_schema.TABLES, rangos, statistics_status, … | 10.150.49.100, 10.150.12.130, 10.129.5.179<br>[new PDO, shell_exec, PHPMailer] |
| `start` | Proceso batch | — | manual | — | — |
| `stop` | Proceso batch | — | cron 15 y 21h | — | — |
| `up` | Proceso batch | — | cron */5 | — | — |

### 9. Procesos /home/oxigeno — tools

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `apn.rmv.php` | Proceso batch | setMmsHSS | 🔴 manual / sin llamador | W: UPDATE core.apn<br>R: core.apn | 10.147.10.7, 10.150.31.80, 192.168.201.20<br>[new PDO, fsockopen] |
| `celda.frecuente.php` | Proceso batch | getHss | 🔴 manual / sin llamador | W: INSERT trafico_frontera<br>R: ss_req, subscribers_ens, reportes.subscribers_pcrf, reportes.subscrib… | 10.150.31.80<br>[new PDO, curl_init] |
| `ens.apn.php` | Proceso batch | getHss | 🔴 manual / sin llamador | W: INSERT subscribers_pcrf_apn<br>R: ss_req, subscribers_ens, subscribers_hss | 10.150.31.80<br>[new PDO, curl_init] |
| `mms.php` | Proceso batch | getMmsCGW, setMmsHSS, getMmsDGW | cron :15 | W: TRUNCATE mmsinfo, INSERT mmsinfo, INSERT mmshss, UPDATE mmshss, UPDAT…<br>R: networkelement, mmsinfo, mmshss, volte, GSMA_TAC | 10.147.10.7, 10.150.31.80, 192.168.201.20<br>[new PDO, fsockopen] |
| `mnp.php` | Proceso batch | setMnp | 🔴 manual / sin llamador | W: UPDATE core.mnp<br>R: core.mnp | 10.147.10.7, 10.150.31.80, 192.168.202.20<br>[new PDO, fsockopen] |
| `pcrf.cuota.php` | Proceso batch | getHss | 🔴 manual / sin llamador | W: INSERT subscribers_pcrf_apn<br>R: ss_req, subscribers_ens, reportes.subscribers_pcrf, reportes.subscrib… | 10.150.31.80<br>[new PDO, curl_init] |
| `voicemail.php` | Proceso batch | notificarMail | cron 09h | W: DELETE notificacion, INSERT notificacion, DELETE mensaje, INSERT mens…<br>R: vm_smsnotification_backup, vm_emailnotification, vm_message, vm_user,… | 10.150.30.74, 10.150.12.173, 10.150.49.100, 10.150.12.…<br>[pg_connect, new PDO, PHPMailer] |

### 10. VLR (/var/www/html/vlr)

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `script.js` | Otro | goto, generateBreadcrumbs, searchByPath, searchData, render, escapeHT… | — | W: UPDATE the<br>R: scan.php, bytes | — |
| `index.php` | Otro | — | — | — | — |
| `scan.php` | Otro | scan | — | — | — |
| `msc_export.php` | Otro | getMscExport, getMscFtp, raw_list, formatFile, exportFile | — | W: TRUNCATE msoftx<br>R: msc.msoftx | 192.168.200.4, 192.168.204.4<br>[new PDO, fsockopen] |

### 11. Estadísticas

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `alarma__.php` | Otro | — | — | R: control, control_ | 10.129.4.208, 10.129.4.151<br>[ssh2_connect] |
| `index.php` | Otro | traficoActual | — | — | — |
| `mail__.php` | Otro | — | — | R: traf_total_num_corto, prov_numero_esp, prov_nc | 10.129.2.20, 10.129.2.5 |
| `sms_eficiencia.php` | Otro | traficoPlataforma · acciones: list | — | — | — |
| `sms_eficiencia__.php` | Otro | eficiencia_plataforma · acciones: TOT_PROC, TOT_MT, TOT_MTMO, TOT_MTSMPP | — | R: control, sms1_ | — |
| `sms_num_corto_falta_actualizar__.php` | Otro | trafico_total, trafico_num_corto, expirado_num_corto, proveedores, bu… | — | R: traf_total_num_corto, prov_numero_esp, traf_num_corto, texpir_num_cor… | 10.129.4.208, 10.129.2.45, 10.129.2.46, 10.129.2.43, 1… |
| `sms_num_grupo_falta_actualizar__.php` | Otro | trafico_num_grupo, expirado_num_grupo | — | R: traf_grupo, texpir_grupo | 10.129.4.208, 10.129.2.43, 10.129.2.23, 10.131.4.35, 1… |
| `sms_num_operadora__.php` | Otro | trafico_operadora, trafico_todas, trafico_tigo, trafico_vox, trafico_… · acciones: TODAS, VOX, TIGO, CLARO | — | R: traf_operadoras, control, tefic_operadoras | — |
| `sms_rbt__.php` | Otro | RBT, rbt_todos, rbt_compra, rbt_copyatune, rbt_renovacion, who_called · acciones: TODOS, COPYATUNE, RENOVACION, COMPRA | — | R: compra, copyatune, renovacion, voicemail | — |
| `sms_trafico.php` | Otro | traficoPlataforma · acciones: list | — | — | — |
| `sms_utilizacion__.php` | Otro | utilizacion_plataforma | — | R: control, sms1_registros | — |
| `test__.php` | Otro | — | — | W: INSERT history | — |

### 12. Top-level y SMS

| Archivo | Tipo | Qué hace / de dónde sale | Quién lo llama | Datos | Equipos |
|---|---|---|---|---|---|
| `exagono.html` | Otro | drawCircle, initialize | — | — | — |
| `graylist_v3.php` | Otro | getIMSI | — | — | 10.150.30.18<br>[curl_init] |
| `index.php` | Otro | — | — | — | — |
| `index.php` | Pantalla | Pantalla del portal; carga personal.index.js | Navegador (menú) | — | — |
| `phpinfo.php` | Otro | — | — | — | — |
| `silencioso.php` | Otro | — | — | — | 10.150.30.18, 10.131.2.45, 10.143.11.12<br>[SmppClient] |
| `test.php` | Otro | secured_encrypt, secured_decrypt, encryptIt | — | — | — |
---

## 13. Librerías de terceros (no revisadas)

Se listan por carpeta. No se auditó su código: son dependencias conocidas. Para la migración importan por licencia, versión y vulnerabilidades, no por lógica propia.

| Carpeta | Archivos | Qué es |
|---|---|---|
| `oxigeno/js/highcharts-10.0.0/` | ~1115 | Librería de gráficos Highcharts, con ejemplos y recursos |
| `oxigeno/library/` | 44 | PHPMailer, nusoap, php-excel-reader, phpsec, qqFileUploader. **Incluye archivos propios**: `discovery.php`, `site.php`, `smpp.php`, `sftp.sh` |
| `estadisticas/includes/` | 41 | jQuery UI 1.8.4, PHPMailer y `conexion_db*.php` (propios) |
| `oxigeno/js/vendors/` | 39 | jQuery, Bootstrap, select2, flatpickr, fullcalendar, moment, sweetalert, etc. |
| `oxigeno/rpm/` | 6 | Explorador de archivos (2018) y `phantomjsService.rar` (18 MB) |
| `oxigeno/js/phantomjs/` | 5 | PhantomJS para exportar gráficos |
| `sms/lib/` | 4 | Cliente SMPP (`smppclient.class.php`, `gsmencoder`, `sockettransport`) |
| `lib/mail/` | 4 | PHPMailer de los procesos batch |
| `estadisticas/xajax/` | 3 | Framework xajax (AJAX de 2011) |

> **Nota:** `oxigeno/library/` y `estadisticas/includes/` mezclan terceros con código propio. Los propios (`smpp.php`, `conexion_db*.php`, `discovery.php`, `site.php`) sí deberían revisarse en la migración. 🔴 Solo se confirmó el uso de `library/smpp.php` (recuperar clave y avisos por SMS).

---

## 14. Datos generados (no es código)

Archivos que producen los procesos o los usuarios. Solo se miró nombre, tamaño y fecha; nunca el contenido.

| Carpeta | Cantidad | Qué contiene | Quién los crea |
|---|---|---|---|
| `/var/www/html/reportes/` | 113 | CSV `DATOS-0-30_*` (11 GB, el último del 11/11/2026). Permisos `777`, publicados en el puerto 80 | 🔴 No se encontró el código |
| `/var/www/html/vlr/Duplicados/MSC/` y `/USN/` | 142 | Exportaciones `.txt` del VLR. Las últimas, del 15/07/2026 | `ws/vlr/getFtp.php` (MSC). 🔴 USN sin origen identificado |
| `/var/www/html/oxigeno/uploads/rf/` | 3 | `GSM.xlsx`, `UMTS.xlsx`, `LTE.xlsx`. Se regeneran a las 02:00 | `celdas/file.discovery.php` |
| `/var/www/html/oxigeno/uploads/export/` | — | `Sitios_y_Celdas_<usuario>_<fecha>.xlsx` | Exportaciones de Sitio y Celda |
| `/var/log/oxigeno/` | 60 | `access_*`, `lbs_*`, `sitesee_*`, `calendar_*` | `checkcookie.php` y los `setLog` |
| `/home/oxigeno/celdas/log/` | — | `cell.full_<fecha>-<hora>.log`. Se borran a los 30 días | `celdas.full.check.2024.php` |
| `/home/oxigeno/celdas/txt.txt` | 1 | Archivo de 3 MB del 15/03/2026 | 🔴 Sin uso identificado |

---

## 15. Resumen de lo pendiente (`🔴 sin llamador visto`)

Archivos de código propio para los que **no se encontró quién los usa**. Candidatos a dar de baja o a confirmar con Néstor. Es el principal valor del catálogo para la migración: separa lo vivo de lo muerto.

| Grupo | Archivos sin llamador identificado |
|---|---|
| Copias con sufijo | `getue_.php`, `getue_2.php`, `calendar_.php`, `getFtp_.php`, `getpsanalytics_tabla_vieja.php`, `_site.php`, `_cell.php`, `getsitemaps_sin_ca.php`, `ugwLocalizar2018/2019/2021/2023/2023_oct/2025_x.php`, `vUgwLocalizar2019.php` |
| Pantallas sin menú | `maintenance.php`, `ftthmonitor.php` (carga un JS que no existe), `traffic_.php` |
| Reportes sin cron | `asueir.php`, `asueir_kml.php`, `msc_export.php`, `traffic_last*.php`, `IMS.php`, `traffic_dpi_subscribers.php`, `testmail.php` |
| Herramientas sueltas | `tools/apn.rmv.php`, `mnp.php`, `celda.frecuente.php`, `ens.apn.php`, `pcrf.cuota.php` |
| Celdas (copias) | `celdas.full.check.php`, `_06-10-2023`, `_multibeam`, `borrar_agosto_core.check.2024.php`, `ret.discovery*.php`, `celdas.rru.php`, `celdas.ret.antenna.php`, `____pdo_test.php` |
| LaRed / FTTH | `setinfo.php`, `delpdpradius.php`, `ftth/huawei/status.php` |
| Pruebas | `phpinfo.php`, `test.php`, `exagono.html`, `graylist_v3.php`, `sms/silencioso.php` |
| Cobertura | `cobertura/`, `coberturaV2/`, `coberturaKMZ/` (mapas públicos) |

> **Importante:** "sin llamador visto" significa que no se encontró referencia **en el código local**. Algunos se llaman desde afuera (otro servidor, un favorito, un cron de otra máquina) o a mano. Antes de dar de baja cualquiera, confirmar con Néstor.
