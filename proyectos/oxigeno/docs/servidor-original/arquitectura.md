# Oxígeno original: arquitectura

> **Fecha:** 2026-12-03 · Volver al [índice](README.md)
> Indicadores: ✅ visto en el código o en la evidencia · 🟡 inferencia razonable · 🔴 pendiente de validar.

---

## 1. Qué es Oxígeno

Oxígeno es una **caja de herramientas interna del área técnica** que corre en un único servidor (`10.150.31.80`). No es un sistema: son cuatro tipos de piezas que comparten máquina, usuario (`oxigeno`) y bases de datos.

| Pieza | Qué resuelve | Quién la usa |
|---|---|---|
| **Portal Oxígeno** (puerto 2020) | Localizar líneas en el mapa, administrar el inventario de sitios y celdas, ver estadísticas de red y agendar trabajos programados | Personal técnico con usuario del dominio |
| **Servicios de LaRed** (puerto 80) | Devolver a otra aplicación (svatool) la ficha de una línea ya armada en HTML | Otra aplicación, no una persona |
| **Procesos automáticos** (cron) | Recibir CDR de EIR y SMSC, recorrer la red Huawei por el U2020, generar planillas y reportes | Nadie los dispara a mano |
| **Backend Huawei** (Python 2, puerto 8080 y socket) | Consultar HSS, UPCC, MSC y MNP por MML | Lo usan el portal y LaRed |

> **Nota:** el nombre "Oxígeno" se usa para todo, pero el backend Huawei es solo una parte. El [análisis del backend](../analisis-backend-original.md) lo cubre en detalle.

---

## 2. Contexto del servidor

```mermaid
flowchart LR
    U["Usuarios técnicos<br/>(navegador)"] -- "HTTP :2020<br/>pantallas y ws/" --> P
    SV["svatool<br/>(otra aplicación)"] -- "HTTP :80 GET<br/>/lared/getue, /lared/gethss" --> L
    CR["cron del usuario oxigeno"] -- "lanza" --> J

    subgraph OX["Servidor oxigeno 10.150.31.80"]
        P["Portal Oxígeno<br/>/var/www/html/oxigeno"]
        L["LaRed<br/>/var/www/html/lared"]
        J["Procesos PHP<br/>/home/oxigeno"]
        B["Backend Huawei<br/>getLbs.py :8080 · getHss.py socket"]
        M[("MySQL local<br/>imei · smsc · core · reportes")]
    end

    P -- "lee y escribe<br/>esquema celdas" --> VAS[("PostgreSQL vas<br/>10.150.48.59")]
    L -- "lee celdas" --> VAS
    J -- "escribe inventario,<br/>alarmas y recursos" --> VAS
    P -- "lee CDR" --> CDR[("PostgreSQL cdr<br/>10.150.31.68/.69 · SIS 10.150.49.217")]
    P & L & J -- "lee y escribe" --> M
    P & L -- "HTTP :8080" --> B
    B -- "MML :7776 / :6000" --> HW["HSS viejo · UPCF · MSC · MNP"]
    P & L & J -- "MML :31114" --> U2["U2020 10.147.10.7"]
    P & L -- "Telnet :23" --> UGW["UGW viejos"]
    J -- "socket CDR :5002 y otros" --> EIR["Plataformas EIR y SMSC"]
    P & J -- "SMTP" --> MAIL["Relay 10.150.49.100"]
    P -- "LDAP :3268" --> AD["Directorio 10.129.4.177"]
    J -- "HTTP GET" --> SS["SiteSee 10.150.12.173"]
```

**Cómo leerla.** A la izquierda están quienes inician algo: personas, otra aplicación o cron. En el centro, las cuatro piezas del servidor. A la derecha, los sistemas externos. Cada flecha dice el protocolo y si se lee o se escribe.

- ✅ La base principal **no está en el servidor**: el portal guarda usuarios, sitios, celdas, calendario y auditoría en PostgreSQL `vas` (`10.150.48.59`, esquema `celdas`). Archivo: `ws/config.vas.php`.
- ✅ La MySQL local guarda lo que llega por socket (CDR de EIR y SMSC) y lo que generan MMS y las herramientas. Archivos: `spatch/eir/eir.php`, `spatch/sms/sms.php`, `tools/mms.php`.
- ✅ Los equipos de red se consultan por tres caminos: el backend Python (MML directo), el U2020 (MML centralizado) y Telnet a los UGW viejos. Archivos: `lib/huawei/*.py`, `ws/lbs/ugwLocalizar2025.php`, `celdas/*.check*.php`.

Respaldo: `/etc/httpd/conf/httpd.conf` (líneas 415–460), `ws/config.*.php`, crontab de `oxigeno` y [sección 9.3](../analisis-backend-original.md#93-equipos-y-quién-habla-con-quién).

---

## 3. Componentes y datos

```mermaid
flowchart TB
    subgraph WEB["Portal :2020"]
        PG["Pantallas PHP<br/>lbs, site, cell, calendar…"]
        JS["js/app/personal.*.js"]
        WS["Servicios ws/*<br/>(responden JSON)"]
        PG --> JS -- "POST ws/…  action=…" --> WS
    end
    subgraph LARED["LaRed :80"]
        GUE["lared/getue.php"]
        GH["lared/gethss.php"]
    end
    LOC["ws/lbs/ugwLocalizar2025.php<br/>ws/lbs/ugwLocalizar2026.php"]
    LBS["getLbs.py :8080"]
    HSSPY["getHss.py<br/>hssServiceOpt.sock"]
    CEL[("celdas.site · cell · outofservice<br/>calendar · user · auditlocalizador")]
    IMEI[("MySQL imei<br/>IMEI_LAST_EVENT · GSMA_TAC · tablas por fecha")]
    SMSC[("MySQL smsc<br/>tablas por fecha · statistics_*")]
    CORE[("MySQL core<br/>mmsinfo · mmshss")]

    WS -- "HTTP GET msisdn" --> LOC
    GUE -- "HTTP GET msisdn" --> LOC
    WS -- "HTTP GET msisdnN/F" --> LBS
    GUE -- "HTTP GET msisdnN/F" --> LBS
    GH -- "socket Unix" --> HSSPY
    WS -- "lee y escribe" --> CEL
    GUE -- "lee" --> CEL
    WS -- "lee" --> IMEI
    GUE -- "lee" --> IMEI
    WS -- "lee" --> SMSC

    subgraph CRON["Procesos de cron"]
        EIRP["eir.php ×2"] --> IMEI
        IMP["imei.php"] -- "consolida" --> IMEI
        SMSP["sms.php ×5"] --> SMSC
        SMCP["smsc.php"] -- "consolida y estadísticas" --> SMSC
        CHK["celdas.full.check · core.check<br/>celdas.outofservice · file.discovery"] -- "escribe" --> CEL
        MMS["mms.php"] --> CORE
    end
```

**Cómo leerla.** Arriba, las dos entradas web. Las pantallas del portal nunca hablan directo con la base: cada pantalla carga un JS que envía `POST` a un servicio en `ws/`, con un campo `action`. Abajo, los procesos de cron que **alimentan** las tablas que el portal después solo lee.

Respaldo: `<script src="js/app/…">` al final de cada pantalla (por ejemplo `lbs.php:540-553`), `url:` en cada `js/app/personal.*.js` y los `INSERT`/`UPDATE` de cada script. El detalle está en el [manual técnico, sección 4](manual-tecnico.md#4-datos-quién-escribe-y-quién-lee).

---

## 4. Flujos principales

### 4.1 Localizador desde el portal

```mermaid
sequenceDiagram
    actor U as Usuario
    participant JS as personal.lbs.js
    participant GP as ws/lbs/getProfile.php
    participant UL as ugwLocalizar2026.php
    participant LB as getLbs.py :8080
    participant DB as vas (celdas)
    U->>JS: Escribe la línea y Enter
    JS->>GP: POST linea, action=getProfile
    GP->>GP: ¿sesión y permiso localizador = 1?
    GP->>UL: GET msisdn (sesión de datos)
    UL-->>GP: "SESION CONECTADA A 4G…|mcc|mnc|lac|ci|imei|UGW"
    alt Hay sesión 4G
        GP->>LB: GET msisdnN (consulta normal)
    else Sin sesión 4G
        GP->>LB: GET msisdnF (fuerza la localización)
    end
    LB-->>GP: |ESTADO|TIEMPO|VLR|…|IMSI|…|
    GP->>DB: busca sitio y celda (getSiteCell)
    GP->>DB: INSERT celdas.auditlocalizador
    GP-->>JS: JSON con lbs, sitesee, roaming, message
    JS-->>U: Marcador en el mapa y ficha
```

**Cómo leerla.** De arriba hacia abajo, en orden de tiempo. El bloque `alt` es la decisión más importante: si la línea tiene sesión 4G, la ubicación sale del gateway y al HSS se le pide la consulta normal (`N`). Si no, se pide la **forzada** (`F`), que hace que el HSS consulte al VLR.

Respaldo: `js/app/personal.lbs.js:173-220` (`localizarMsisdn`), `ws/lbs/getProfile.php:22-155` (rama 4G) y `:156-330` (rama 2G/3G), `getSesionPdp` en la línea 471 y `getService` en la línea 487.

### 4.2 Localizador desde LaRed

```mermaid
sequenceDiagram
    participant SV as svatool (lared/lbs.php)
    participant GU as lared/getue.php
    participant UL as ugwLocalizar2025.php
    participant LB as getLbs.py :8080
    participant DB as vas · imei · OTA
    SV->>GU: GET msisdn (12 dígitos, sin login)
    GU->>UL: GET msisdn
    UL-->>GU: sesión de datos
    alt Sesión 4G
        GU->>LB: GET msisdnN
    else Otra
        GU->>LB: GET msisdnF
    end
    GU->>DB: celda, equipo (IMEI), cobertura 4G del distrito, OTA
    GU-->>SV: HTML con pestañas (servicio, ubicación, restricciones, equipo)
```

**Cómo leerla.** Es el mismo recorrido que el del portal, pero **sin usuario ni permisos**: cualquiera que llegue al puerto 80 obtiene la ficha. La respuesta es HTML listo para incrustar, no JSON, y no se registra en `auditlocalizador`.

Respaldo: `lared/getue.php:12-60` (validación y rama 4G), `:258` (forzada), `:1107-1150` (`getSesionPdp` y `getService`), `:1072` (`getPERMITIDO`), `:1037` (`getOTA`) y `:1050` (`echo $retornar`).

### 4.3 Recepción y consolidación de EIR y SMSC

```mermaid
flowchart LR
    CR5["cron cada 5 min<br/>spatch/eir/up all"] -- "si no corre, lanza" --> E1["eir.php eir001"] & E2["eir.php eir002"]
    TC[("imei.table_control<br/>ip · puerto · tabla · último dato")] -- "lee" --> E1
    E1 -- "socket: comando 0 + fecha del último dato" --> PE["Plataforma EIR"]
    PE -- "líneas CDR" --> E1
    E1 -- "INSERT tabla_fecha_n" --> T[("imei: tablas por fecha")]
    E1 -- "actualiza último dato" --> TC
    CRH["cron 03:00 y cada hora 09–23"] --> IM["imei.php"]
    T -- "lee" --> IM
    IM -- "GET TERMSTATE por IMSI" --> HSS["HSS viejo 192.168.201.20"]
    IM -- "consulta" --> ORA["Oracle OTA y contratos"]
    IM -- "escribe" --> LAST[("IMEI_LAST_EVENT<br/>IMEI_EVENT_HISTORY")]
```

**Cómo leerla.** Hay dos ritmos. El **watchdog** asegura que los colectores estén siempre conectados y reciban CDR en tiempo casi real. La **consolidación** de `imei.php` arma después las tablas que consultan el localizador y el historial de IMEI. El colector SMSC (`sms.php` ×5 y `smsc.php` a las 02:00) sigue el mismo patrón con la base `smsc`, y además se corta a las 15:00 y a las 21:00.

Respaldo: `spatch/eir/up`, `spatch/eir/eir.php:44-140` (`main`), `spatch/eir/imei.php:26-60` (`validar`) y `:1383-1410` (`getHSS`), `spatch/sms/smsc.php:24-60` (`main`).

### 4.4 Planillas RF, inventario y reportes

```mermaid
flowchart LR
    C1["cron 03:03, 12:03, 18:03, 21:03<br/>celdas.full.check.2024.php"] -- "MML: lista NE, celdas, TAI/LAI, RET, RRU" --> U2["U2020"]
    C1 -- "INSERT/UPDATE site, cell, huawei*,<br/>parameter*, statistics" --> VAS[("vas · celdas")]
    C2["cron 02:00<br/>file.discovery.php"] -- "lee cell, site, parameter*" --> VAS
    C2 -- "escribe" --> X["uploads/rf/GSM.xlsx<br/>UMTS.xlsx · LTE.xlsx"]
    UC["Usuario en Celda"] -- "Descargar RF" --> X
    C3["cron 09:00<br/>curl :2020/reporting/dailyreport.php"] -- "lee auditlocalizador del día anterior" --> VAS
    C3 -- "correo" --> MAIL["Relay SMTP"]
    C4["cron 03:00, 07:00 (día 3), 09:00<br/>curl SiteSee/reporting/*.php"] -- "HTTP GET, respuesta descartada" --> SS["SiteSee 10.150.12.173"]
```

**Cómo leerla.** Los chequeos de celdas mantienen el **inventario** del portal sincronizado con la red real. Las planillas RF son una foto diaria de ese inventario. Los reportes de SiteSee solo se **disparan** desde Oxígeno: lo que pasa después de la flecha hacia `10.150.12.173` ocurre en otro servidor y no se ve desde acá.

Respaldo: `celdas/celdas.full.check.2024.php` (funciones `mainController`, `getCell4G`, `setNewCell`, `setStatisticsSiteCell`), `celdas/file.discovery.php:40-50` (rutas y borrado de las planillas anteriores), `ws/sitesee/cell.php:1596-1600` (descarga), `reporting/dailyreport.php` (`summary`, `sendMailSummaryHL`) y el crontab.

---

## 5. Dependencias externas

| Sistema | Dirección | Lo usa | Para qué | Si falla |
|---|---|---|---|---|
| PostgreSQL `vas` | `10.150.48.59` | Portal, LaRed y chequeos de celdas | Usuarios, inventario, calendario, auditoría y alarmas | 🟡 El portal no deja ingresar: `config.vas.php` devuelve "No se pudo conectar a la base de datos VAS" y no hay usuario contra el cual validar |
| PostgreSQL `cdr` | `10.150.31.68` y `.69` | Charging Gateway y fuera de servicio | CDR de datos agregados | Estadísticas vacías |
| PostgreSQL SIS | `10.150.49.217` | Tracking PS | Historial de celdas por línea | Tracking sin datos |
| PostgreSQL FTTH | `10.129.4.135` | FTTH | Estado de OLT | Pantalla FTTH vacía |
| Oracle OTA | `10.129.2.123` | Historial de IMEI, LaRed (`getOTA`) y `imei.php` | Datos OTA del equipo | La pestaña Equipo queda incompleta |
| Oracle contratos | `10.150.31.79`, `10.150.31.215` | `imei.php` (`camaleon`) | Relación línea–contrato | 🟡 La consolidación IMEI queda incompleta |
| Oracle SIGAT | `10.129.5.139` | Calendario | Registra los trabajos programados | 🟡 El evento se guarda igual, pero no llega a SIGAT |
| EIR (consulta de lista) | `10.150.30.150:5004` | Localizador | Saber si el IMEI está en lista negra | No se marca la lista |
| Plataformas EIR / SMSC (CDR) | 🔴 En `table_control` (predeterminadas `10.150.30.150:5002` y `10.150.30.17`) | Colectores | Recibir CDR | Las tablas por fecha dejan de crecer |
| U2020 | `10.147.10.7:31114` | Localizador, chequeos de celdas, MMS, RET/RRU desde Sitio | Consultas MML centralizadas | Sin ubicación por UDG y sin inventario actualizado |
| UGW viejos | `192.168.208.7`, `192.168.210.7` | Localizador | Sesión de datos | Sin ubicación por esos gateways |
| HSS viejo | `192.168.201.20` | Backend Python, `imei.php`, `mms.php`, `tools/` | Datos del abonado | Localizador sin datos del abonado; MMS e IMEI incompletos |
| MSC ASU / CDE | `192.168.200.4`, `.204.4` | VLR | Exportar abonados del VLR | Subscribers MSOFTX no funciona |
| Directorio LDAP | `10.129.4.177:3268` | Login | Validar usuario del dominio | Solo entran los usuarios locales |
| Relay SMTP | `10.150.49.100` | Reportes, calendario y alertas | Correo | No llegan correos |
| SiteSee | `10.150.12.173` | Cron | Reportes remotos y base `voicemail` | Reportes no generados |
| Google Maps y servicios `sva.personaldata.net.py` | Internet | Mapas, país y operadora en roaming | Visualización | Mapa sin capa o roaming sin país |
| svatool | 🔴 1 IP | Llama a LaRed | Ficha de línea para otra aplicación | — |

---

## 6. Puertos y raíces web

| Puerto | Raíz | Qué atiende | Uso del 03/11 al 03/12/2026 |
|---|---|---|---|
| 80 | `/var/www/html/` | `lared/`, `estadisticas/`, `sms/silencioso.php`, `graylist_v3.php`, `reportes/` y `index.php` (redirige al login del 2020) | ✅ 49.934 `getue` y 614 `gethss`. El resto es tráfico de escáneres |
| 2020 | `/var/www/html/oxigeno/` | Portal | ✅ 451.319 pedidos desde 294 IP |
| 2021 | `/var/www/html/vlr/` | Explorador de archivos de exportaciones del MSC | 🟡 Solo picos el día 3 de cada mes con rutas típicas de escáner (`/cgi-bin/`, `/admin.php`) |
| 8080 | `getLbs.py` | Backend Huawei | Local |

✅ Las dos raíces principales usan URL sin `.php`: `.htaccess` reescribe `/lbs` → `lbs.php` (`oxigeno/.htaccess` y `lared/.htaccess`).
