# Análisis técnico del backend original de Oxígeno

> **Fecha:** 2026-11-27
> **Fuente:** `huawei 1.rar`, enviado por Néstor Cardozo por Teams el 2026-11-27. Carpeta `huawei/`: 10 archivos, 1.683 líneas.
> **Alcance:** solo lectura del código. El 2026-12-02 se relevó el servidor (`oxigeno.personal.com.py` = `10.150.31.80`), también en modo solo lectura: ver [sección 9](#9-relevamiento-del-servidor-2026-12-02).
> **Objetivo:** documentar qué hace cada archivo antes de traducirlo a Python 3 respetando su estructura.

Indicadores: ✅ visto en el código · 🟡 inferencia razonable · 🔴 pendiente de validar con Néstor o en el servidor.

> **Advertencia:** el código trae usuarios y contraseñas en texto plano. Este documento no los repite. Ver [Seguridad](#7-seguridad).

---

## 1. Visión general

El backend es un conjunto de **servicios en Python 2** que consultan los equipos Huawei de la red móvil y devuelven el resultado ya armado en **HTML** (o en texto separado por `|`). El frontend en PHP (`svatool.personal.com.py/lared/login.php`) se limita a mostrar ese HTML.

```
                  Navegador
                      │
         ┌──────────────────────────┐
         │ Front PHP (svatool)      │
         └──────────────────────────┘
              │ socket Unix (archivo local)          HTTP :8080 sin autenticación
              ▼                                               ▼
   ┌───────────────────────┐                       ┌───────────────────────┐
   │ getHss.py             │                       │ getLbs.py             │
   │ HTML con 9 pestañas   │                       │ resumen "|a|b|c|"     │
   └───────────────────────┘                       └───────────────────────┘
      │      │      │      │                                  │
    hss.py upcc.py msc.py mnp.py  ◄───────────────────────────┘ (usa hss.py)
      │      │      │      │
     HSS   UPCC    MSC    MNP        ← equipos Huawei por MML (TCP)
   :7776  :7776  :6000   :7776

   getUgw.py (socket Unix aparte) → UGW por Telnet :23   ← DESACTIVADO en start/stop/up
```

| Tipo | Archivos | Función |
|---|---|---|
| **Servicios** (procesos que quedan escuchando) | `getHss.py`, `getLbs.py`, `getUgw.py` | Reciben un pedido, consultan los equipos y devuelven la respuesta |
| **Módulos** (librerías) | `hss.py`, `upcc.py`, `msc.py`, `mnp.py` | Uno por equipo: conexión, login, comandos MML y armado del HTML |
| **Scripts de operación** | `start`, `stop`, `up` | Arrancar, detener y revivir los servicios |

✅ Todos los servicios usan el mismo esquema: `fork()` para quedar en segundo plano, guardan el PID en `/tmp/*.pid` y crean un proceso hijo por cada conexión.

---

## 2. Servicios

### 2.1 `getHss.py` (121 líneas): servicio principal del front

| Campo | Detalle |
|---|---|
| Función | Arma la pantalla completa de una línea: 9 pestañas en HTML |
| Escucha en | ✅ Socket Unix `/var/www/html/lared/hssServiceOpt.sock`, permisos `0777` |
| Entrada | El número de línea como texto (lee hasta 256 bytes). O `CANLOC:ISDN=<número>` para cancelar la localización |
| Salida | HTML con pestañas Bootstrap |
| PID | `/tmp/hssServiceOpt.pid` |
| Usa | `hss`, `upcc`, `msc`, `mnp` |

**Pestañas que arma:**

| Pestaña | Sale de | Comando MML |
|---|---|---|
| 1 Localización | `hss.lstHtml` | `GET TERMSTATE` |
| 2 EPS (4G) | `hss.lstHtml` | `LST EPS` |
| 3 VoLTE | `hss.lstHtml` | `LST VOLTETAG` |
| 4 APN | `hss.lstHtml` | `LST OPTGPRS`, más `LST APNTPL`, `LST QOSTPL` y `LST EPSQOSTPL` por cada plantilla |
| 5 SGSN | `hss.lstHtml` | `LST SGSNNUM` |
| 6 Categorías | `hss.lstHtml` | `LST SUB ... DETAIL=TRUE` |
| 7 PCRF | `upcc.getHtml` | `LST PSRV`, `LST PQUOTA` |
| 8 VLR | `msc.getHtml` | `DSP USRINF` |
| 9 MNP | `mnp.getHtml` | `LST SEMSISDN` |

✅ Si el HSS responde que la línea no existe (`3001`), deshabilita las pestañas 2 a 8 y deja solo Localización y MNP: la línea es de otra operadora.

🟡 **Un pedido abre 4 sesiones MML seguidas** (HSS, UPCC, MSC y MNP) y manda unos 10 a 15 comandos. Si un equipo tarda, toda la pantalla tarda.

**Problemas encontrados:**
- ✅ **`CANLOC` no funciona.** Llama a `cancelLoc(...)`, que no existe en este archivo (está en `hss.py` y además necesita el socket). La excepción se traga con `except: pass` y el front recibe una respuesta vacía. 🟡 En la práctica, el botón de "remover línea", si existe en el front, no hace nada.
- ✅ Importa `cgi`, que no usa. **Ese módulo ya no existe en Python 3.13 y posteriores**, así que el archivo falla al arrancar en Python 3.14.
- ✅ La variable `sock` se usa antes de crearse. Funciona de casualidad: la primera vuelta falla y el `except` crea el socket.
- ✅ No tiene `if __name__ == '__main__'`: el código principal corre apenas se importa el archivo.

### 2.2 `getLbs.py` (106 líneas): resumen para otros sistemas

| Campo | Detalle |
|---|---|
| Función | Devuelve un resumen de la línea en una sola fila separada por `\|`. LBS = *Location Based Services* |
| Escucha en | ✅ **TCP `10.150.31.80:8080`**, cualquiera puede conectarse. Comentario en el código: `isva.personal.com.py` |
| Entrada | Pedido HTTP `GET /msisdnX=<número>` |
| Salida | Texto: `\|STATUS\|EDAD\|VLR\|MCC\|MNC\|LAC\|CELL-ID\|ACCESO\|IMSI\|ISDN\|CardType\|EPS\|APN\|PCRF\|CUOTA\|...\|` (unos 40 campos) |
| PID | `/tmp/lbsServiceOpt.pid` |
| Usa | `hss.lstSummary` (y este, a su vez, `upcc` y `mnp`) |

| Modo | Qué hace |
|---|---|
| `msisdnC=` (chequeo) | Solo localización y datos básicos |
| `msisdnN=` (normal) | Además APN, categorías, PCRF y última actualización |
| `msisdnF=` (forzar) | Como el normal, pero **fuerza la localización** consultando al VLR (`OnHLR=DEPVLR`) |

- 🔴 **No se sabe quién consume este servicio.** No es el front PHP, que usa `getHss`. Hay que preguntárselo a Néstor: puede ser otro sistema interno, por el comentario sobre `isva`.
- ✅ **No tiene autenticación.** Cualquiera que llegue a `10.150.31.80:8080` obtiene la localización (celda), el IMSI y los servicios de cualquier línea.
- ✅ Los modos `F` y `N` no limpian el número que llega por la URL (el modo `C` sí). Ver [Seguridad](#7-seguridad).

### 2.3 `getUgw.py` (299 líneas): sesiones de datos en el UGW (desactivado)

| Campo | Detalle |
|---|---|
| Función | Consulta o borra la sesión de datos (PDP) de una línea en los gateways de datos UGW |
| Escucha en | ✅ Socket Unix `/tmp/ugwServiceOpt.sock` |
| Equipos | `huaweiUGWASU` (UGWFDO1) y `huaweiUGWCDE` (UGWCDE1), **por Telnet, puerto 23**. Comentario: `192.168.208.7` y `192.168.210.7` |
| Entrada | `GETPDP:ISDN=`, `DELPDP:ISDN=` o `GETULI:ISDN=` |

| Pedido | Qué hace | Tipo |
|---|---|---|
| `GETPDP` | `display pdpcontext msisdn ...` en los dos UGW y lo muestra como tabla | Lectura |
| `GETULI` | Mismo comando, pero devuelve solo IMEI, ubicación, hora de inicio y APN separados por `\|` | Lectura |
| `DELPDP` | `deactive pdpcontext msisdn ...`: **corta la sesión de datos** | ⚠️ Escritura |

- ✅ **Está desactivado:** su bloque en `start`, `stop` y `up` está comentado.
- 🔴 Preguntar a Néstor si se necesita. El UGW no está en la lista de equipos nuevos (UDM, UPCF, MAE).

---

## 3. Módulos por equipo

Los cuatro módulos repiten el mismo patrón:
- `send()` manda el comando y lee hasta `---    END`.
- `s()` conecta y hace el login.
- Una función por comando MML, más `getHtml()` para la pestaña.
- ✅ Todos pasan el número a `5959` + los últimos 8 dígitos. Asumen que toda línea es `5959XXXXXXXX`.
- ✅ Todos comparan el `RETCODE` contra el **texto exacto** de la línea, por ejemplo `"RETCODE = 0 SUCCESS0001:Operation is successful"`. Si el equipo nuevo cambia una coma en el mensaje, la pestaña queda vacía sin dar error.
- ✅ Todos descartan las primeras 3 líneas de la respuesta (`res[3:]`) y esperan el `RETCODE` en la siguiente. 🔴 Hay que verificar que el UDM y el UPCF nuevos respeten esa misma cantidad de líneas de cabecera.

### 3.1 `hss.py` (594 líneas): HSS, que pasa a ser el UDM

| Campo | Detalle |
|---|---|
| Equipo viejo | ✅ `192.168.201.20:7776`, login `LGI: HLRSN=1, ...`, timeout de 25 s |
| Equipo nuevo | ✅ UDM `10.148.48.88` (CAR) y `10.148.37.88` (FRA). Login verificado con el usuario `lared` |

| Función | Comando MML | Tipo |
|---|---|---|
| `getLocation` | `GET TERMSTATE: ... OnHLR=FALSE, LOCATION=TRUE ...` | Lectura |
| `getLocationForce` | `GET TERMSTATE: ... OnHLR=DEPVLR ...` | Lectura, pero 🟡 hace que el HSS consulte al VLR (actividad en la red) |
| `getSub` | `LST SUB: ISDN=..., DETAIL=TRUE` | Lectura |
| `getEps` | `LST EPS` | Lectura |
| `getVoLte` | `LST VOLTETAG` | Lectura |
| `getMme` | `LST MMEINFO` (✅ no se usa en ningún lado) | Lectura |
| `getGprs` | `LST OPTGPRS` | Lectura |
| `getSgsnNum` | `LST SGSNNUM` | Lectura |
| `getLocationUpdate` | `LST DYNSUB: ..., CONTENT=ALL` | Lectura |
| `getApnName`, `getQosName`, `getEpsQosName` | `LST APNTPL`, `LST QOSTPL`, `LST EPSQOSTPL` | Lectura |
| `cancelLoc` | `SND CANCELC: ..., DEST=ALL` | ⚠️ **Escritura**: desregistra la línea de la red |
| `lstSummary` | Combina varias de las anteriores, más UPCC y MNP | Arma el texto `\|...\|` de `getLbs` |
| `lstHtml` | Combina varias de las anteriores | Arma las pestañas 1 a 6 de `getHss` |

Detalles de la conversión:
- ✅ Pasa LAC y Cell-ID de hexadecimal a decimal.
- ✅ Muestra los anchos de banda de QoS en Mbps, incluido 5G (`AMBRNRUL` y `AMBRNRDL`).
- ✅ Marca los APN con `CHARGE` 7 o 5 como "PCRF".

Problemas encontrados:
- ✅ En `lstSummary`, `if not s == 0` compara la **función** `s`, no el socket, así que siempre da verdadero. Si la conexión falla, termina en `ERROR TCP/IP` por otro camino.
- ✅ En `lstHtml`, `qosup` y `qosdw` pueden quedar sin definir si falta una línea en la respuesta. Eso rompe la pestaña APN, y por el `except` general de `getHss`, **toda la pantalla**.

### 3.2 `upcc.py` (236 líneas): UPCC/PCRF, que pasa a ser el UPCF

| Campo | Detalle |
|---|---|
| Equipo viejo | ✅ `192.168.201.132:7776`, login `LGI: HLRSN=1, ...`, **sin timeout** |
| Equipo nuevo | ✅ UPCF `10.148.50.89` (CAR) y `10.148.39.89` (FRA). Login verificado con `lared` |

| Función | Comando MML | Tipo | ¿Se usa? |
|---|---|---|---|
| `getServices` | `LST PSRV` | Lectura | ✅ Sí |
| `getQuota` | `LST PQUOTA: ..., REALTIMEFLAG=True` | Lectura | ✅ Sí |
| `delService` | `LST PSRV` (✅ a pesar del nombre, **solo lee**) | Lectura | No |
| `addSubscriber` | `ADD PSUB` | ⚠️ Escritura | **No: no la llama nadie** |
| `delSubscriber` | `RMV PSUB` | ⚠️ Escritura | **No** |
| `addService` | `ADD PSRV` | ⚠️ Escritura | **No** |
| `getHtml` | — | Pestaña 7: tabla de servicios, fechas y cuota usada/total en GB | ✅ `getHss` |
| `getCuotaUpcc` | — | Texto `PCRFPROV=...` para el resumen de `getLbs`, con nombres de plan conocidos (`SDBQOS01`, `SDBQOS02`, `SMARTDEF`) | ✅ `hss.lstSummary` |

- ✅ **`RETCODE 12302 "The subscriber does not exist"` es un caso previsto**: la pantalla muestra *"La línea no existe en PCRF"*. 🟡 El `12302` que nos dio el UPCF nuevo en la prueba del 2026-11-27 probablemente significa que esa línea no tiene perfil en el PCRF, y no que el formato esté mal: el código viejo usa el mismo `USRIDENTIFIER="5959..."`.
- ✅ Lee las tablas de `LST PSRV` y `LST PQUOTA` **por posición de columna** (`split()[17]`, `[21]`, `q[11]`…). Si el UPCF nuevo agrega o reordena una columna, los datos salen corridos o falla. 🔴 Validar con una respuesta real exitosa.

### 3.3 `msc.py` (97 líneas): MSC/VLR

| Campo | Detalle |
|---|---|
| Equipos | ✅ `huaweiMSCCDE` y, si no la encuentra ahí, `huaweiMSCASU` (por nombre: dependen de `/etc/hosts` o del DNS). **Puerto 6000**, sin timeout |
| Login | ✅ `LGI: OP="...", PWD="...";` (formato distinto al del HSS) |
| Comandos | `USE ME:MEID=5;` y después `DSP USRINF:UNT=MSISDN,D=K'<número>;` |
| Salida | Pestaña 8: en qué VLR (MSOFTX CDE o ASU) está registrada la línea |

- ✅ Si no la encuentra en CDE, abre la conexión a ASU **sin cerrar la primera**, que queda abierta.
- 🔴 El MSC no está en la lista de equipos nuevos. Hay que preguntar si sigue y cuál es su IP.

### 3.4 `mnp.py` (113 líneas): portabilidad numérica

| Campo | Detalle |
|---|---|
| Equipo | ✅ `192.168.202.20:7776`, login `LGI:SYSNO=1, ...`, sin timeout |
| Comando | `LST SEMSISDN:USRNUM="<número>";` |
| Salida | Pestaña 9 (operadora actual con logo) y `getMccMnc()` para el resumen |

| `Routing Number Index` | Operadora |
|---|---|
| 401 | 744-01 VOX |
| 402 | 744-02 CLARO |
| 404 | 744-04 TIGO |
| 65535 | 744-05 PERSONAL |

- 🔴 El MNP no está en la lista de equipos nuevos. Hay que preguntar si sigue y cuál es su IP.

---

## 4. Scripts de operación

| Script | Qué hace |
|---|---|
| `start` | Si `getLbs.py` y `getHss.py` están corriendo, los mata (`kill -TERM`) y los vuelve a lanzar. Si no, los lanza |
| `stop` | Mata `getLbs.py` y `getHss.py` |
| `up` | Lanza `getLbs.py` y `getHss.py` **solo si no están corriendo**. 🟡 Es un *watchdog* que probablemente corre por cron cada pocos minutos. 🔴 Confirmar en el servidor |

- ✅ Ruta fija: `/home/oxigeno/lib/huawei/`.
- ✅ Buscan el proceso con `ps -ef | grep`. Usan `[[ ]]`, que es sintaxis de bash, pero no tienen la línea `#!/bin/bash` al principio.
- ✅ `getUgw.py` está comentado en los tres scripts.

---

## 5. Equipos y conexiones

| Equipo | Dirección vieja | Puerto | Protocolo | Módulo | Equivalente nuevo |
|---|---|---|---|---|---|
| HSS | `192.168.201.20` | 7776 | MML | `hss.py` | ✅ UDM `10.148.48.88` / `10.148.37.88` |
| UPCC | `192.168.201.132` | 7776 | MML | `upcc.py` | ✅ UPCF `10.148.50.89` / `10.148.39.89` |
| MNP | `192.168.202.20` | 7776 | MML | `mnp.py` | 🔴 Sin definir |
| MSC CDE / ASU | `huaweiMSCCDE` / `huaweiMSCASU` | 6000 | MML | `msc.py` | 🔴 Sin definir |
| UGW ASU / CDE | `huaweiUGWASU` / `huaweiUGWCDE` | 23 | Telnet | `getUgw.py` (desactivado) | 🔴 Sin definir |
| MAE | — | — | — | Ninguno | ✅ `10.147.10.7:31114`, en la lista nueva pero sin código que lo use |

---

## 6. Qué hay que cambiar para pasarlo a Python 3

Cambios mínimos para que corra en Python 3.14 sin cambiar el comportamiento:

| Cambio | Dónde | Motivo |
|---|---|---|
| Sacar `import cgi` | `getHss.py` | El módulo ya no existe en Python 3.13+ |
| `import thread` → sacarlo | `getUgw.py` | No existe en Python 3 y no se usa |
| `print "..."` → `print("...")` | `getUgw.py` | Sintaxis de Python 2 |
| `0777` → `0o777` | `getHss.py`, `getUgw.py` | Sintaxis de Python 2 |
| Pasar de texto a bytes en sockets (`.encode()` / `.decode()`) | Todos | En Python 3 los sockets trabajan con bytes |
| Actualizar las IP de HSS y UPCC | `hss.py`, `upcc.py` | Equipos nuevos |
| Sacar las credenciales a un archivo fuera de git | `hss.py`, `upcc.py`, `msc.py`, `mnp.py`, `getUgw.py` | Seguridad |
| Ajustar rutas `/home/oxigeno/lib/huawei/` | `start`, `stop`, `up` | Nueva ubicación en el contenedor |

Cambios recomendados, para decidir con Néstor:
- Arreglar `CANLOC` o quitarlo.
- Agregar timeout a `upcc`, `msc` y `mnp`, para que un equipo caído no cuelgue la pantalla.
- Cambiar los scripts `start`, `stop` y `up` por servicios de systemd, que reinician solos.
- 🔴 Definir cómo se conecta el front de svatool con el backend en el contenedor: el socket Unix solo funciona en la misma máquina.

---

## 7. Seguridad

| Riesgo | Detalle | Severidad |
|---|---|---|
| Credenciales en el código | ✅ 5 juegos de usuario y contraseña en texto plano (HSS, UPCC, MNP, MSC, UGW), y el `.rar` circuló por Teams | 🔴 Alta: rotarlas antes de producción |
| `getLbs.py` sin autenticación | ✅ Devuelve IMSI y celda de cualquier línea a quien se conecte al 8080 | 🔴 Alta |
| Socket con permisos `0777` | ✅ Cualquier usuario del servidor puede consultar | Media |
| Número sin validar | ✅ En `getLbs` (modos F y N) y en `upcc`, `msc` y `mnp`, el número se mete en el comando MML sin limpiarlo. 🟡 El corte a 8 caracteres limita mucho lo que se podría inyectar, pero no lo impide del todo | Media |
| Funciones de escritura | ✅ `SND CANCELC`, `ADD/RMV PSUB`, `ADD PSRV` y `deactive pdpcontext` existen. 🟡 En esta versión ninguna se ejecuta: `CANLOC` está roto, las de `upcc` no se llaman y `getUgw` está desactivado | Baja hoy, alta si se reactivan |
| Telnet al UGW | ✅ Usuario y contraseña viajan sin cifrar | Media, si se reactiva |

---

## 8. Preguntas para Néstor

Las respuestas que salieron del [relevamiento del servidor](#9-relevamiento-del-servidor-2026-12-02) están marcadas.

1. ~~¿El `.rar` es la última versión estable, o hay una más nueva en el servidor?~~ ✅ Es la misma. Solo cambió la IP del UPCC en `upcc.py`.
2. ~~¿Quién consume `getLbs.py` (`10.150.31.80:8080`)?~~ ✅ El mismo servidor: el localizador web (`getProfile.php`) y `lared/getue.php`.
3. ¿Siguen en uso el MSC, el MNP y el UGW? 🟡 Las IP están en `/etc/hosts` y en el código (ver 9.3). Falta saber si responden y cuáles reemplazan los equipos nuevos.
4. ¿El front tiene un botón que mande `CANLOC`? Hoy no funciona.
5. ¿Las funciones de alta y baja del PCRF (`addSubscriber`, `addService`…) las usa algún otro script que no esté en el `.rar`?
6. ~~¿`up` corre por cron?~~ ✅ Sí, cada 5 minutos.
7. ¿Cómo prefiere conectar el front de svatool con el backend en el cluster?
8. ~~¿La pestaña PCRF muestra datos en producción con el UPCF nuevo?~~ ✅ Sí, para alrededor del 10 % de las líneas consultadas, igual que antes del cambio (ver 9.6). El `12302` es la respuesta normal para una línea sin perfil en el PCRF. Falta probar `oxigeno.consulta` con una línea que tenga plan.
9. **Nueva:** el localizador saca la celda del UGW viejo y de los UDG por U2020 (ver 9.4). ¿Es esa la fuente que hay que migrar para la ubicación?

---

## 9. Relevamiento del servidor (2026-12-02)

> **Alcance:** solo lectura, con el usuario `alfonzel_opr` y los comandos de `sudo` del ticket de Acceso Seguro. Las credenciales que aparecen en el código y en el crontab no se copian aquí.

### 9.1 Plataforma

| Tema | Resultado |
|---|---|
| Sistema operativo | ✅ CentOS Stream 8, sin soporte desde mayo de 2024 |
| Python del backend | ✅ `/usr/bin/python` = **2.7.18**. Python 3.6.8 está instalado pero no se usa |
| Procesos | ✅ `getLbs.py` y `getHss.py` corren como `oxigeno` desde el 18/11 a la noche. Hay hijos `<defunct>`: los procesos no recogen a los hijos que terminan |
| Watchdog | ✅ cron de `root`: `*/5 * * * * /home/oxigeno/lib/huawei/up` |
| Puertos en escucha | ✅ `80`, `2020`, `2021` (httpd); `10.150.31.80:8080` (`getLbs.py`); `*:3306` (MySQL, en todas las interfaces); `22` |
| Otras funciones del servidor | ✅ Por cron: base de IMEI (EIR), base del SMSC, chequeo de celdas, reportes hacia SiteSee (`10.150.12.173`), voicemail, MMS y reporte diario del LBS. **El servidor es mucho más que el backend Huawei** |

### 9.2 Código desplegado frente al `.rar`

✅ Comparado con `sha256sum` y con `diff`, con las credenciales tapadas:

| Archivo | Resultado |
|---|---|
| `getHss.py`, `getLbs.py`, `getUgw.py` | Idénticos |
| `hss.py`, `msc.py` | Mismo código. El hash cambia solo por las credenciales |
| `mnp.py` | Mismo código, más una línea comentada con otra contraseña |
| `upcc.py` | **Cambió la IP: `192.168.201.132` → `10.148.50.89`** (UPCF nuevo de CAR). Modificado el 18/11 a las 23:26. Mismo login (`HLRSN=1`, usuario `lared`) y mismo formato de número (`'5959'` + últimos 8 dígitos) |

> **Nota:** como el login y el formato son los mismos que usa `oxigeno.consulta` en el cluster, el `12302` del UPCF 🟡 probablemente también aparezca en producción. Ver la pregunta 8.

### 9.3 Equipos y quién habla con quién

✅ De `/etc/hosts`, del código y de las conexiones abiertas (`ss`):

| Equipo | Dirección | Puerto | Usado por | Estado |
|---|---|---|---|---|
| HSS viejo (`huaweiHSSASU`) | `192.168.201.20` | 7776 | `hss.py`, a través de `getLbs` y `getHss` | ✅ **En uso**: había sesiones abiertas de `getLbs.py`. Todavía no apunta al UDM |
| UPCF nuevo (CAR) | `10.148.50.89` | 7776 | `upcc.py` | ✅ Configurado desde el 18/11 |
| MNP | `192.168.202.20` | 7776 | `mnp.py` | 🔴 No se vio tráfico; no está en `/etc/hosts` |
| MSC ASU / CDE | `192.168.200.4` / `192.168.204.4` | 6000 | `msc.py` | 🔴 No se vio tráfico |
| UGW ASU / CDE | `192.168.208.7` / `192.168.210.7` | 23 (Telnet) | `ugwLocalizar2026.php` | Ver 9.4 |
| USN ASU / CDE (MME/SGSN) | `192.168.208.4` / `192.168.210.4` | — | Solo en `/etc/hosts` | 🔴 No se encontró quién lo usa |
| U2020 | `10.147.10.7` | 31114 | `ugwLocalizar2026.php` (UDG de FRA y CAR) | Ver 9.4 |

**Quién consume el 8080 (`getLbs.py`):**

- ✅ `oxigeno/ws/lbs/getProfile.php` (localizador web), función `getService`: `http://oxigeno.personal.com.py:8080/msisdnF=` o `msisdnN=`.
- ✅ `lared/getue.php` (líneas 1135 y 1138), con las mismas URL. Una versión anterior apuntaba a `isva.personal.com.py`.
- ✅ El front `lared/gethss.php` usa el socket `hssServiceOpt.sock` (`getHss.py`).

### 9.4 De dónde sale la ubicación

✅ El localizador **no saca la celda del HSS**. `getProfile.php` la pide a `ugwLocalizar2026.php` (`getSesionPdp`), que lee la **sesión de datos activa en el gateway de paquetes**:

```
 getProfile.php (localizador web)
   ├── getService  ──► :8080 getLbs.py ──► HSS viejo 192.168.201.20  (datos del abonado, VLR)
   └── getSesionPdp ─► ugwLocalizar2026.php
                         ├── UGW ASU 192.168.208.7:23  Telnet: display pdpcontext msisdn …
                         ├── UGW CDE 192.168.210.7:23  Telnet: display pdpcontext msisdn …
                         └── U2020 10.147.10.7:31114   MML:   DSP SESSIONINFO  (UDGFRA1, UDGCAR1)
                                                       → ECGI / TAI (4G) o CGI (2G/3G)
```

- ✅ De la sesión saca `ECGI` y `TAI` (4G) o `CGI` (2G/3G). Con eso arma la celda (`74405-<LAC/TAC>-<CI>`) y la busca en la base de celdas.
- ✅ Los UDG nuevos (`UDGFRA1`, `UDGCAR1`) se consultan **a través del U2020**, no directo.
- 🟡 Por eso `TERMSTATE`, `SGSNNUM` y `MMEINFO` vuelven vacíos en el UDM: la ubicación no está ahí, está en la sesión del gateway. Solo funciona si la línea tiene una sesión de datos abierta.
- ✅ Leer la sesión es una consulta: no genera tráfico hacia el terminal, a diferencia de `OnHLR=DEPVLR`.

### 9.5 Hallazgos de seguridad

| Hallazgo | Riesgo |
|---|---|
| ✅ El crontab de `root` tiene, en una línea comentada, la contraseña de `root` de MySQL de `10.150.12.173` en texto plano | 🔴 Alta: rotarla |
| ✅ El `sudo` del ticket permite `vi`, `vim`, `less`, `find`, `python`, `php` y `su - oxigeno`. Todos permiten abrir una consola de `root`, así que en la práctica el acceso es `root` completo | 🔴 Alta: informar a Seguridad |
| ✅ MySQL escucha en `*:3306` | Media: verificar si el firewall lo limita |
| ✅ El localizador guarda en `celdas.auditlocalizador` el MSISDN, IMSI, IMEI y la celda de cada consulta, y lo mismo queda en `/var/log/oxigeno/lbs_*.log` | Media: datos personales en logs, revisar retención |
| ✅ Credenciales del U2020 y de los equipos en el código PHP | 🔴 Alta, igual que en el backend Python |

### 9.6 Pruebas complementarias (2026-12-02)

**PCRF en producción.** ✅ Se leyó solo el campo `pcrf` de la auditoría del localizador (`/var/log/oxigeno/lbs_*.log`), con los números tapados en el servidor antes de bajar el resultado. Son 465 consultas entre el 10/11 y el 02/12:

| Período | UPCC/UPCF consultado | Con plan (`SI - PLAN: …`) | Sin perfil (`NO`) |
|---|---|---|---|
| 10/11 al 18/11 | UPCC viejo `192.168.201.132` | 15 de 208 (7 %) | 193 |
| 19/11 al 02/12 | UPCF nuevo `10.148.50.89` | 25 de 257 (10 %) | 232 |

- ✅ El UPCF nuevo devuelve planes (`SMARTDEF`, `SDBQOS03`, `SB_PC01`…) con el mismo login y el mismo formato de número que `oxigeno.consulta`.
- 🟡 La mayoría de las líneas no tienen perfil en el PCRF, ni antes ni ahora. Las 3 líneas que probamos con `12302` probablemente estén en ese grupo: no es un error de formato ni de permisos.
- 🔴 Confirmar con una línea que en el localizador muestre `SI - PLAN`: `python3 -m oxigeno.verificar <número>` debería dar "SÍ, tiene perfil".

**Alcance desde `FDO-OXIGENO-APP` a las fuentes de ubicación.** ✅ Conexión TCP sin login (`/dev/tcp`, 5 s):

| Destino | Puerto | Ruta | Resultado |
|---|---|---|---|
| U2020 `10.147.10.7` | 31114 | vía `192.168.0.9` (FDO-GW-OAM) | ✅ Abierto |
| UPCF `10.148.50.89` (control) | 7776 | vía `192.168.0.9` | ✅ Abierto |
| UGW ASU `192.168.208.7` | 23 | vía `192.168.0.254` (salida por defecto) | ❌ Sin respuesta |
| UGW CDE `192.168.210.7` | 23 | vía `192.168.0.254` | ❌ Sin respuesta |
| UGW CAR `10.170.17.122` | 23 | vía `192.168.0.254` | ❌ Sin respuesta |

- ✅ El contenedor ya llega al U2020, que es por donde el localizador consulta los UDG nuevos (`UDGFRA1`, `UDGCAR1`). No hace falta pedir ruta ni regla para esa parte.
- 🟡 Los UGW viejos solo se alcanzarían agregando una ruta por FDO-GW-OAM y una regla en `ACL-OVN-1`. 🔴 Antes de pedirlo, confirmar con Néstor si siguen en servicio o si los UDG los reemplazaron.
- 🔴 Para consultar el U2020 hace falta un usuario propio de solo lectura. No corresponde usar el que está en el código PHP.
