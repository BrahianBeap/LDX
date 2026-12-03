# Análisis técnico del backend original de Oxígeno

> **Fecha:** 2026-11-27
> **Fuente:** `huawei 1.rar`, enviado por Néstor Cardozo por Teams el 2026-11-27. Carpeta `huawei/`: 10 archivos, 1.683 líneas.
> **Alcance:** solo lectura del código. El 2026-12-02 se relevó el servidor (`oxigeno.personal.com.py` = `10.150.31.80`), también en modo solo lectura: ver [sección 9](#9-relevamiento-del-servidor-2026-12-02). El 2026-12-03 se completó el inventario de tareas y aplicaciones del servidor: ver [9.7](#97-inventario-de-tareas-y-aplicaciones-2026-12-03).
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
| Watchdog | ✅ Crontab del usuario `oxigeno`: `*/5 * * * * /home/oxigeno/lib/huawei/up`. `root` no tiene crontab propio (corregido el 2026-12-03) |
| Puertos en escucha | ✅ `80`, `2020`, `2021` (httpd); `10.150.31.80:8080` (`getLbs.py`); `*:3306` (MySQL, en todas las interfaces); `22` |
| Otras funciones del servidor | ✅ Por cron: base de IMEI (EIR), base del SMSC, chequeo de celdas, reportes hacia SiteSee (`10.150.12.173`), voicemail, MMS y reporte diario del LBS. **El servidor es mucho más que el backend Huawei**. Detalle en [9.7](#97-inventario-de-tareas-y-aplicaciones-2026-12-03) |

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
| UGW ASU / CDE | `192.168.208.7` / `192.168.210.7` | 23 (Telnet) | `ugwLocalizar2025.php` y `ugwLocalizar2026.php` | Ver 9.4 |
| USN ASU / CDE (MME/SGSN) | `192.168.208.4` / `192.168.210.4` | — | Solo en `/etc/hosts` | 🔴 No se encontró quién lo usa |
| U2020 | `10.147.10.7` | 31114 | `ugwLocalizar2025.php` y `ugwLocalizar2026.php` (UDG de FRA y CAR); también `core.check`, `celdas.full.check`, `celdas.outofservice` y `mms.php` (ver 9.7) | Ver 9.4 |

**Quién consume el 8080 (`getLbs.py`):**

- ✅ `oxigeno/ws/lbs/getProfile.php` (localizador web), función `getService`: `http://oxigeno.personal.com.py:8080/msisdnF=` o `msisdnN=`.
- ✅ `lared/getue.php` (líneas 1135 y 1138), con las mismas URL. Una versión anterior apuntaba a `isva.personal.com.py`.
- ✅ El front `lared/gethss.php` usa el socket `hssServiceOpt.sock` (`getHss.py`).

### 9.4 De dónde sale la ubicación

✅ El localizador **no saca la celda del HSS**. La pide por HTTP a un script `ugwLocalizar<año>.php` (función `getSesionPdp`), que lee la **sesión de datos activa en el gateway de paquetes**. Hay **dos consumidores y cada uno usa una versión distinta** (verificado en el código el 2026-12-03):

| Consumidor | Archivo y línea | Versión que llama | Evidencia de uso (log de Apache del puerto 2020, 03/12/2026 de 03:11 a 11:47) |
|---|---|---|---|
| `lared/getue.php` (front `lared`, puerto 80) | `/var/www/html/lared/getue.php:1114` | ✅ `ugwLocalizar2025` (líneas 1109–1113: versiones 2017 a 2023, comentadas) | ✅ **692** pedidos a `ugwLocalizar2025` |
| `oxigeno/ws/lbs/getProfile.php` (localizador web del portal, llamado desde `js/app/personal.lbs.js:191`) | `/var/www/html/oxigeno/ws/lbs/getProfile.php:473` | ✅ `ugwLocalizar2026` | ✅ **10** pedidos a `getProfile` y 10 a `ugwLocalizar2026` |

- ✅ Las dos versiones consultan las mismas fuentes (las mismas IP y los mismos comandos). La 2026 (modificada el 21/05/2026) solo agrega una condición al procesar la respuesta de cobro en línea.
- 🟡 Por volumen, el consumidor principal del localizador es `getue.php`, no el portal.
- ✅ En disco hay otras 6 versiones (`2018`, `2019`, `2021`, `2023`, `2023_oct`, `2025_x`) que no llama ningún consumidor y no aparecen en el log.

```
 lared/getue.php ──getSesionPdp──► ugwLocalizar2025.php ─┐
 oxigeno/ws/lbs/getProfile.php ──getSesionPdp──► ugwLocalizar2026.php ─┤  mismas fuentes:
                                                                        ├── UGW ASU 192.168.208.7:23  Telnet: display pdpcontext msisdn …
                                                                        ├── UGW CDE 192.168.210.7:23  Telnet: display pdpcontext msisdn …
                                                                        └── U2020 10.147.10.7:31114   MML:   DSP SESSIONINFO  (UDGFRA1, UDGCAR1)
                                                                                                       → ECGI / TAI (4G) o CGI (2G/3G)
 getue.php y getProfile.php ──getService──► :8080 getLbs.py ──► HSS viejo 192.168.201.20  (datos del abonado, VLR)
```

- ✅ De la sesión saca `ECGI` y `TAI` (4G) o `CGI` (2G/3G). Con eso arma la celda (`74405-<LAC/TAC>-<CI>`) y la busca en la base de celdas.
- ✅ Los UDG nuevos (`UDGFRA1`, `UDGCAR1`) se consultan **a través del U2020**, no directo.
- 🟡 Por eso `TERMSTATE`, `SGSNNUM` y `MMEINFO` vuelven vacíos en el UDM: la ubicación no está ahí, está en la sesión del gateway. Solo funciona si la línea tiene una sesión de datos abierta.
- ✅ Leer la sesión es una consulta: no genera tráfico hacia el terminal, a diferencia de `OnHLR=DEPVLR`.

### 9.5 Hallazgos de seguridad

| Hallazgo | Riesgo |
|---|---|
| ✅ El crontab del usuario `oxigeno` (no el de `root`, corregido el 2026-12-03) tiene, en la línea comentada `# BACKUP DB`, la contraseña de `root` de MySQL de `10.150.12.173` en texto plano. Cualquiera que entre como `oxigeno` la puede leer | 🔴 Alta: rotarla |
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

### 9.7 Inventario de tareas y aplicaciones (2026-12-03)

> **Alcance:** solo lectura en `oxigeno` (`10.150.31.80`, zona horaria `America/Asuncion`, -03). Se leyeron los crontabs, los timers de systemd, la configuración de Apache, `/var/log/cron`, los logs de acceso de Apache y los scripts **como texto**, sin ejecutarlos. No se consultaron equipos de red ni líneas. Las credenciales, los números de abonado y las direcciones de correo de los destinatarios se dejaron fuera.

**Cómo leer la columna de evidencia.** `/var/log/cron` solo prueba que cron **lanzó** la tarea. Que **terminó bien** se deduce de otra señal: un archivo de salida con fecha posterior, una base local modificada o un proceso vivo. Si el resultado se escribe en otro servidor, desde acá no hay evidencia.

#### 9.7.1 Tareas de la aplicación (crontab de `oxigeno`)

✅ Todas corren con el usuario `oxigeno` y descartan la salida (`&>/dev/null`), así que **los errores no quedan registrados en ningún lado**.

| Tarea | Horario | Script real | Qué hace | Último lanzamiento (`/var/log/cron`) | Evidencia de que terminó bien |
|---|---|---|---|---|---|
| Watchdog del EIR | Cada 5 min | `spatch/eir/up all` → `php spatch/eir/eir.php eir001` y `eir002` | Si un colector no está corriendo, lo lanza. Cada colector abre un socket a una plataforma EIR (la IP está en la base local `imei`), recibe CDR e inserta en tablas por fecha | 03/12/2026 11:35 | ✅ Los 2 procesos estaban vivos a las 11:36. 🟡 Arrancaron el 03/12 a las 10:05: se habían caído y el watchdog los relanzó |
| Base de IMEI | 03:00 y cada hora de 09:00 a 23:00 | `spatch/eir/imei.php` | En la base local `imei` arma la relación IMSI–MSISDN–IMEI más reciente y su historial (`IMEI_LAST_EVENT_NEW`, `IMEI_EVENT_HISTORY_NEW`). Además se conecta a una base Oracle | 03/12/2026 11:00 | 🟡 La carpeta de la base `imei` cambió el 03/12 a las 11:08 |
| Watchdog del SMSC | Cada 5 min | `spatch/sms/up all` → `php spatch/sms/sms.php sms001` a `sms005` | Igual que el del EIR, con 5 flujos de CDR del SMSC hacia la base local `smsc` | 03/12/2026 11:35 | ✅ Los 5 procesos estaban vivos, iniciados el 02/12 a las 21:05 |
| Corte del SMSC | 15:00 y 21:00 | `spatch/sms/stop all` | Detiene los `sms.php`. El watchdog los vuelve a lanzar en menos de 5 minutos | 02/12/2026 21:00 | ✅ Los procesos se relanzaron a las 21:05, así que el corte funcionó |
| Consolidación del SMSC | 02:00 | `spatch/sms/smsc.php` | Rota las tablas por fecha y calcula `statistics_status` y `statistics_delay` en la base `smsc`. Manda un correo "SMSC - Oxigeno" a 1 destinatario por el relay `10.150.49.100` | 03/12/2026 02:00 | 🟡 La carpeta de la base `smsc` cambió el 03/12 a las 02:05. No se verificó el envío del correo |
| Backend Huawei | Cada 5 min | `lib/huawei/up` | Ver [sección 4](#4-scripts-de-operación) y 9.1 | 03/12/2026 11:35 | ✅ `getLbs.py` y `getHss.py` vivos |
| Chequeo del núcleo | Minuto 20 de cada hora | `celdas/core.check.2024.php` | Consulta el U2020 (`10.147.10.7`) y los UGW por Telnet. Guarda capacidad y uso en `celdas.resource`, en PostgreSQL `10.150.48.59` | 03/12/2026 11:20 | 🔴 Sin evidencia local: escribe en otro servidor |
| Chequeo completo de celdas | 03:03, 12:03, 18:03 y 21:03 | `celdas/celdas.full.check.2024.php` | Por MML a través del U2020 trae la configuración TAI/LAI/GCI y la carga en `celdas.huaweitailai` (`10.150.48.59`) | 03/12/2026 03:03 | ✅ `celdas/log/cell.full_2026_12_03-03_03.log` escrito a las 03:21, con datos de celdas hasta la última línea |
| Celdas fuera de servicio | Cada 10 min | `celdas/celdas.outofservice.php` | Lee alarmas del U2020 y CDR de `10.150.31.68` y `10.150.31.69`. Actualiza `celdas.outofservice` y `celdas.huaweioutofservice` (`10.150.48.59`) | 03/12/2026 11:30 | 🔴 Sin evidencia local: escribe en otro servidor |
| Discovery de RF | 02:00 | `celdas/file.discovery.php` | Arma `uploads/rf/LTE.xlsx`, `UMTS.xlsx` y `GSM.xlsx` del portal con datos de `10.150.48.59` | 03/12/2026 02:00 | ✅ Los 3 archivos tienen fecha 03/12 02:00 |
| Reporte SiteSee de celdas | 09:00 | `curl http://10.150.12.173/SiteSee/reporting/PGceldas.php` | **Se dispara desde Oxígeno, pero se procesa en `10.150.12.173`.** El código no está en este servidor | 03/12/2026 09:00 | 🔴 Sin evidencia: la respuesta se descarta |
| KPI de celdas (SiteSee) | 03:00 | `curl …/SiteSee/reporting/cdr.svakpi.cellsite.php` | Ídem, se procesa en `10.150.12.173` | 03/12/2026 03:00 | 🔴 Sin evidencia |
| Resumen DPI (SiteSee) | Día 3 de cada mes, 07:00 | `curl …/SiteSee/reporting/cdr.svakpi.dpi.php` | Ídem, se procesa en `10.150.12.173` | 03/12/2026 07:00 | 🔴 Sin evidencia |
| Reporte diario del LBS | 09:00 | `curl http://oxigeno.personal.com.py:2020/reporting/dailyreport.php` → `/var/www/html/oxigeno/reporting/dailyreport.php` | Recalcula `celdas.dailyreport` (`10.150.48.59`) y manda el correo "Localizador - Reporte Diario" a 2 direcciones, por el relay `10.150.49.100` | 03/12/2026 09:00 | 🔴 No verificado: la tabla y el correo están fuera de este servidor |
| Reporte de voicemail | 09:00 | `tools/voicemail.php` | Lee estadísticas de PostgreSQL `10.150.30.74` y las guarda en la base MySQL `voicemail` de `10.150.12.173` (tablas `notificacion`, `mensaje`, `casilla`). Arma un correo, pero **no tiene destinatarios activos** | 03/12/2026 09:00 | 🔴 Sin evidencia local. 🟡 El correo no le llega a nadie |
| MMS | Minuto 15 de cada hora | `tools/mms.php` | Por el U2020 obtiene las líneas con sesión MMS, las cruza con el **HSS viejo `192.168.201.20`** y carga `mmsinfo` y `mmshss` en la base local `core` | 03/12/2026 11:15 | 🟡 La carpeta de la base `core` cambió el 03/12 a las 11:15 |
| Limpieza de logs de celdas | 20:00 | `find /home/oxigeno/celdas/log/ -mtime +30 -exec rm {} \;` | Borra los logs de celdas de más de 30 días | 02/12/2026 20:00 | 🔴 No verificado |

✅ Hay 7 tareas **comentadas** que no corren: el backup de la base IMEI (es la línea con la contraseña, ver 9.5), `lbs.CellSite`, `3_dpi_apnSendMail`, `cellsite.check`, `abortall`, `trackingMove` y `graylist_v3`.

#### 9.7.2 Tareas de mantenimiento del sistema

Son propias del sistema operativo y no forman parte de la aplicación.

| Tarea | Horario | Usuario | Qué hace | Último lanzamiento |
|---|---|---|---|---|
| `/etc/cron.d/0hourly` → `/etc/cron.hourly/0anacron` | Minuto 01 de cada hora | `root` | Dispara anacron | 03/12/2026 11:01 |
| `cron.daily/logrotate` (anacron) | 1 vez por día, entre 03:00 y 22:00 | `root` | Rota los logs | Sin dato puntual |
| `cron.weekly` y `cron.monthly` | — | — | Vacíos | — |
| `/etc/cron.d/raid-check` | Domingo 01:00 | `root` | Chequeo del RAID | Sin dato puntual |
| `dnf-makecache.timer` | Periódico | `root` | Actualiza la caché de paquetes | 03/12/2026 11:05 |
| `systemd-tmpfiles-clean.timer` | Diario | `root` | Limpia temporales | 02/12/2026 13:08 |
| `unbound-anchor.timer` | Diario 00:00 | `root` | Actualiza la clave raíz de DNSSEC | 03/12/2026 00:00 |

#### 9.7.3 Aplicaciones

| Aplicación | Ruta del código | Qué la inicia o la llama | Evidencia de uso |
|---|---|---|---|
| Portal Oxígeno (localizador, SiteSee, calendario, sitios y celdas, DPI, FTTH, VLR, SMS, tráfico) | `/var/www/html/oxigeno/` | Apache, **puerto 2020** (`VirtualHost 0.0.0.0:2020`) | ✅ 5348 pedidos el 03/12 (03:11 a 11:36) desde 18 IP. Logs `access`, `lbs`, `sitesee` y `calendar` del día y exportaciones de usuarios del 30/11 y del 03/12 |
| Localizador (servicio) | `oxigeno/ws/lbs/ugwLocalizar2025.php` y `ugwLocalizar2026.php` | `getue.php` y `getProfile.php` (ver 9.4) | ✅ 692 y 10 pedidos el 03/12 |
| Front `lared` (svatool) | `/var/www/html/lared/` (`getue.php`, `gethss.php`) | Apache, **puerto 80** (`VirtualHost 0.0.0.0:80`, raíz `/var/www/html/`) | ✅ 673 pedidos el 03/12 desde **1 sola IP**: 665 a `getue` y 8 a `gethss`. 🟡 Probablemente es el servidor de svatool |
| VLR / Duplicados | `/var/www/html/vlr/` | Apache, **puerto 2021** | 🔴 Uso sin confirmar: no se encontró log de acceso |
| Estadísticas de SMS | `/var/www/html/estadisticas/` | Puerto 80 | 🔴 Sin confirmar: no figura entre las rutas pedidas y no cambia desde 2021 |
| SMS silencioso y graylist | `/var/www/html/sms/silencioso.php`, `/var/www/html/graylist_v3.php` | Puerto 80. La tarea de cron de `graylist_v3` está comentada | 🔴 Sin confirmar |
| Colector EIR | `/home/oxigeno/spatch/eir/` | Cron (`up`, `imei.php`) | ✅ Procesos vivos y base `imei` actualizada el 03/12 |
| Colector SMSC | `/home/oxigeno/spatch/sms/` | Cron (`up`, `stop`, `smsc.php`) | ✅ 5 procesos vivos y base `smsc` actualizada el 03/12 |
| Chequeos de celdas | `/home/oxigeno/celdas/` | Cron | ✅ Logs `cell.full` del 03/12. Otras versiones en disco (`celdas.full.check.php`, `*_06-10-2023`, `*_multibeam`, `borrar_agosto_core.check.2024.php`, `ret.discovery*`, `celdas.rru.php`, `celdas.ret.antenna.php`): 🔴 sin uso confirmado |
| Backend Huawei | `/home/oxigeno/lib/huawei/` | Cron (`up`), puerto 8080 y socket | Ver secciones 2 a 4 y 9.3 |
| Bases MySQL locales | `/var/lib/mysql`: `core`, `imei`, `smsc`, `oxigeno`, `reportes`, `hg`, `lared` | Los scripts de arriba | ✅ `core`, `imei` y `smsc` cambiaron el 03/12. Las otras están quietas: `oxigeno` (08/2026), `reportes` (10/11/2026), `hg` (10/2025) y `lared` (01/2024) |

#### 9.7.4 Dependencias que importan para la migración

- ✅ **`mms.php` también consulta el HSS viejo `192.168.201.20`**, igual que `hss.py`. Si se apaga el HSS viejo sin migrar este script, la tarea de MMS deja de cargar `mmshss`. Además usa el U2020.
- ✅ **Los tres reportes de SiteSee se disparan desde Oxígeno, pero se procesan en `10.150.12.173`**: `PGceldas.php`, `cdr.svakpi.cellsite.php` y `cdr.svakpi.dpi.php`. Si Oxígeno se apaga, esos reportes dejan de correr aunque SiteSee siga vivo. Hay que mover el disparo (cron) o confirmar con el dueño de SiteSee que no hacen falta.
- ✅ Además del backend Huawei, dependen del U2020 `core.check.2024.php`, `celdas.full.check.2024.php`, `celdas.outofservice.php` y `mms.php`.

#### 9.7.5 Pendientes

| Pendiente | Motivo |
|---|---|
| Uso del puerto 2021 (`/var/www/html/vlr/`) | 🔴 No se encontró log de acceso |
| Contenido y uso de `/home/oxigeno/ftth/huawei/` | 🔴 No se pudo listar su contenido con los permisos actuales y no se encontró nada que lo llame |
| Herramientas sin llamador identificado: `tools/apn.rmv.php`, `celda.frecuente.php`, `ens.apn.php`, `mnp.php` y `pcrf.cuota.php` | 🔴 Modificadas en 2025 y 2026, pero no están en el cron ni se encontró quién las llama. 🟡 Probablemente se corren a mano |
| Qué proceso atiende cada puerto | 🔴 `ss -p` no está entre los `sudo` permitidos. Se dedujo de Apache y de `ps` |
| IP de las plataformas EIR y SMSC de cada colector | 🔴 Está en las bases `imei` y `smsc`, que no se consultaron |
| Si terminaron bien las tareas que escriben en otro servidor | 🔴 Hay que verificarlo en `10.150.48.59`, `10.150.12.173` y el relay de correo |
| IP que usa el puerto 80 | 🔴 Identificarla y confirmar si es svatool |

### 9.8 Verificación del backend Python desplegado (2026-12-03)

> **Alcance:** se bajaron en solo lectura los 7 `.py` de `/home/oxigeno/lib/huawei/`, enmascarando las credenciales MML en el servidor antes de leerlos. El objetivo fue **verificar** contra el código real lo que las secciones [2](#2-servicios) a [3](#3-módulos-por-equipo) describían a partir del `.rar`.

**Resultado general.** ✅ El código desplegado **coincide** con lo documentado. El único cambio de fondo es la IP del UPCF en `upcc.py` (modificado el 18/11/2026); `hss.py` es del 15/10/2024 y el resto, de 2021. Las secciones [3.1](#31-hsspy-594-líneas-hss-que-pasa-a-ser-el-udm) a [3.4](#34-mnppy-113-líneas-portabilidad-numérica) quedan **verificadas contra lo desplegado**.

**Detalles confirmados o precisados:**

- ✅ **`getHss.py` arma la ficha con 4 conexiones MML independientes:** una al HSS (`hss.s()` → `hss.lstHtml`, pestañas 1-6) y luego `upcc.getHtml` (7), `msc.getHtml` (8) y `mnp.getHtml` (9), cada uno con su propia conexión.
- ✅ **Lógica de pestañas deshabilitadas** (no estaba al detalle): si `GET TERMSTATE` devuelve `RETCODE = 3001`, `hss.lstHtml` corta con "La línea no pertenece a Personal PY" y `getHss.py` **deshabilita las pestañas 2 a 8**, dejando solo Localización (1) y MNP (9).
- ✅ **Comandos MML por función** (confirmados uno a uno): `getLocation` = `GET TERMSTATE … OnHLR=FALSE`; `getLocationForce` = `… OnHLR=DEPVLR`; `getEps` = `LST EPS`; `getVoLte` = `LST VOLTETAG`; `getGprs` = `LST OPTGPRS`; `getApnName`/`getQosName`/`getEpsQosName` = `LST APNTPL`/`QOSTPL`/`EPSQOSTPL`; `getSgsnNum` = `LST SGSNNUM`; `getSub` = `LST SUB … DETAIL=TRUE`; `cancelLoc` = `SND CANCELC … DEST=ALL` (⚠️ escritura).
- ✅ **UPCC/UPCF:** `getServices` = `LST PSRV`, `getQuota` = `LST PQUOTA … REALTIMEFLAG=True`. `getHtml` contempla `RETCODE 12302` (no existe), `12300` (no suscripto) y `0` (ok). Las funciones de escritura (`addSubscriber`, `delSubscriber`, `addService`, `delService`) existen pero **no se llaman**.
- ✅ **MSC:** `getUserInfo` hace `USE ME:MEID=5;` y `DSP USRINF:UNT=MSISDN,D=K'…`. `getHtml` prueba **CDE primero** y, si no encuentra, abre **ASU sin cerrar la conexión anterior**.
- ✅ **MNP:** `getUserInfo` = `LST SEMSISDN`; el `Routing Number Index` mapea 401 = Vox, 402 = Claro, 404 = Tigo, 65535 = Personal.
- ✅ **Funciones muertas en el HSS:** `getMme` (`LST MMEINFO`) y `getLocationUpdate` (`LST DYNSUB`) están definidas pero no se usan.
- ✅ **`getLbs.py`** escucha en `10.150.31.80:8080` y despacha a `hss.lstSummary`: `msisdnC` → modo chequeo (normaliza el número a `5959`+8 con regex); `msisdnN` → normal; `msisdnF` → forzado (`OnHLR=DEPVLR`). 🔴 **Los modos `N` y `F` usan el número crudo de la URL (`headers[0][13:25]`), sin normalizar ni limpiar** — coincide con el riesgo de [7. Seguridad](#7-seguridad).
- ✅ **Patrón común confirmado:** `send()` lee hasta el centinela `---    END`; cada función descarta las 3 primeras líneas (`res[3:]`) y compara el `RETCODE` contra el **texto exacto**. Es el punto más frágil para la migración al UDM/UPCF: un cambio de redacción en el mensaje deja la pestaña vacía sin error.
- ✅ En disco hay una copia vieja `__hss.py` (2021) y los compilados `.pyc` de `hss`, `upcc`, `msc` y `mnp`.
