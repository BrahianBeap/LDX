# Análisis técnico del backend original de Oxígeno

> **Fecha:** 2026-11-27
> **Fuente:** `huawei 1.rar`, enviado por Néstor Cardozo por Teams el 2026-11-27. Carpeta `huawei/`: 10 archivos, 1.683 líneas.
> **Alcance:** solo lectura del código. No se ejecutó nada ni se accedió al servidor viejo (`oxigeno.personal.com.py` = `10.150.31.80`).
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

1. ¿El `.rar` es la última versión estable, o hay una más nueva en el servidor?
2. ¿Quién consume `getLbs.py` (`10.150.31.80:8080`)?
3. ¿Siguen en uso el MSC, el MNP y el UGW? ¿Con qué IP?
4. ¿El front tiene un botón que mande `CANLOC`? Hoy no funciona.
5. ¿Las funciones de alta y baja del PCRF (`addSubscriber`, `addService`…) las usa algún otro script que no esté en el `.rar`?
6. ¿`up` corre por cron?
7. ¿Cómo prefiere conectar el front de svatool con el backend en el cluster?
