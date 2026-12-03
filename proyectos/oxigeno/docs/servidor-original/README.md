# Oxígeno original: documentación del servidor

> **Fecha del relevamiento:** 2026-12-03
> **Servidor:** `oxigeno` (`oxigeno.personal.com.py`, `10.150.31.80`), CentOS Stream 8, zona horaria `America/Asuncion`.
> **Antecedente:** [Análisis del backend original](../analisis-backend-original.md), en especial la [sección 9](../analisis-backend-original.md#9-relevamiento-del-servidor-2026-12-02) y el [inventario 9.7](../analisis-backend-original.md#97-inventario-de-tareas-y-aplicaciones-2026-12-03).

Esta carpeta explica **qué es Oxígeno, cómo está armado y cómo se usa**, para quien recibe el sistema por primera vez. Todo sale del código desplegado en producción, leído como texto, y de la evidencia operativa que ya existe en el servidor: logs de Apache y de cron, y fechas de archivos.

Indicadores: ✅ visto en el código o en la evidencia · 🟡 inferencia razonable · 🔴 pendiente de validar.

---

## Documentos

| Documento | Para qué sirve | Cuándo leerlo |
|---|---|---|
| [arquitectura.md](arquitectura.md) | Las piezas del servidor, con qué sistemas habla y por dónde circulan los datos. Incluye diagramas Mermaid | **Primero**: da el mapa para entender el resto |
| [manual-usuario.md](manual-usuario.md) | Qué puede hacer una persona en el portal y en LaRed, paso a paso, y qué resultados automáticos recibe | Segundo, para entender el sistema desde el uso |
| [manual-tecnico.md](manual-tecnico.md) | Una ficha por módulo, el índice del código propio y qué proceso escribe y lee cada tabla | Tercero, para operar, diagnosticar o migrar |
| [inventario-codigo.md](inventario-codigo.md) | Catálogo con **una fila por archivo** (los 273 propios): quién lo llama, qué datos toca y con qué equipos habla. Incluye la lista de archivos sin uso identificado | De consulta, para ubicar un archivo puntual o planear la migración |

### Orden de lectura sugerido

1. [Arquitectura → 1. Qué es Oxígeno](arquitectura.md#1-qué-es-oxígeno) y [2. Contexto del servidor](arquitectura.md#2-contexto-del-servidor).
2. [Manual de usuario → 2. Localizar una línea](manual-usuario.md#2-localizar-una-línea): es la función con más uso.
3. [Arquitectura → 4. Flujos principales](arquitectura.md#4-flujos-principales).
4. [Manual técnico → 2. Fichas por módulo](manual-tecnico.md#2-fichas-por-módulo), empezando por el localizador y los colectores.
5. [Manual técnico → 5. Hallazgos que afectan la operación](manual-tecnico.md#5-hallazgos-que-afectan-la-operación).

---

## Alcance

| Incluido | Detalle |
|---|---|
| Raíces de Apache | `/var/www/html/` (puerto 80), `/var/www/html/oxigeno/` (2020) y `/var/www/html/vlr/` (2021) |
| Carpeta de la aplicación | `/home/oxigeno/` (`spatch`, `celdas`, `tools`, `ftth`, `lib`) |
| Tareas automáticas | Crontab del usuario `oxigeno`. Ver [9.7](../analisis-backend-original.md#971-tareas-de-la-aplicación-crontab-de-oxigeno) |
| Backend Huawei en Python | Ya documentado en el [análisis del backend](../analisis-backend-original.md). Acá solo se lo ubica en la arquitectura |

**Qué no se hizo**, a propósito: no se ejecutó ni importó ningún script, no se consultaron líneas ni equipos de red y no se abrieron las bases de datos. Las credenciales, los números de abonado y las direcciones personales quedaron afuera desde la extracción.

---

## Qué código se revisó

| Grupo | Archivos | Tratamiento |
|---|---|---|
| Código propio del portal | 23 pantallas PHP, 33 ventanas emergentes (`popups/`), 63 servicios (`ws/`), 26 scripts JS (`js/app/`), 11 reportes (`reporting/`) | Leído e indexado |
| LaRed | `lared/getue.php`, `gethss.php`, `setinfo.php`, `delpdpradius.php` y 2 copias | Leído |
| Procesos en `/home/oxigeno` | Colectores EIR y SMSC, chequeos de celdas, herramientas y FTTH (47 archivos) | Leído |
| Aplicaciones secundarias | `vlr/`, `estadisticas/`, `sms/silencioso.php`, `graylist_v3.php`, `cobertura*/` | Leído |
| Librerías de terceros | PHPMailer, nusoap, php-excel-reader, phpsec, cliente SMPP, Highcharts, jQuery, Bootstrap, xajax, etc. | **Solo inventariadas**, no se revisaron |
| Copias antiguas | Archivos con sufijo `_`, `__`, `_2`, `_x`, fechas o `borrar_` en el nombre | Marcadas como copias. Su uso está 🔴 pendiente salvo que haya evidencia |
| Datos generados | `uploads/`, `reportes/` (11 GB de CSV), `vlr/Duplicados/`, `celdas/txt.txt`, logs | Solo nombre, tamaño y fecha |

---

## Cobertura por módulo

Uso observado en los logs de Apache del 03/11/2026 al 03/12/2026 (puertos 80 y 2020) y del 05/06/2025 al 17/11/2026 (puerto 2021). Los conteos son pedidos HTTP, no personas.

| Módulo | Código revisado | Uso observado | Depende de permisos o del área |
|---|---|---|---|
| [Acceso y usuarios](manual-tecnico.md#21-acceso-y-usuarios) | ✅ | ✅ 176 ingresos (`checklogin`) | 🔴 Nombres de los perfiles en `celdas.profile` |
| [Localizador del portal](manual-tecnico.md#22-localizador-del-portal) | ✅ | ✅ 1316 consultas (`getProfile`) | — |
| [Localizador de LaRed](manual-tecnico.md#23-localizador-de-lared) | ✅ | ✅ 49.934 consultas (`getue`) desde 1 IP | 🔴 Confirmar que la IP es svatool |
| [Servicio de sesión de datos (`ugwLocalizar`)](manual-tecnico.md#24-servicio-de-sesión-de-datos-ugwlocalizar) | ✅ | ✅ 50.049 (2025) y 1306 (2026) | 🔴 Usuario propio de solo lectura en el U2020 |
| [Tracking, historial de IMEI y penitenciarías](manual-tecnico.md#25-tracking-historial-de-imei-y-penitenciarías) | ✅ | ✅ 116 (`imeiTracking`), 57 (`getJail`). Tracking: sin pedidos en el mes | — |
| [Mapa de sitios](manual-tecnico.md#26-mapa-de-sitios-y-encabezado) | ✅ | ✅ 49.682 (`getsitemaps`), 204.013 (`gettopnav`) | — |
| [Sitios, celdas y proyectos](manual-tecnico.md#27-sitios-celdas-y-proyectos) | ✅ | ✅ 815 (`site`), 687 (`cell`), 1020 (`getcelldetail`), 8 (`project`) | — |
| [Calendario de TP](manual-tecnico.md#28-calendario-de-tp) | ✅ | ✅ 1868 | 🔴 Destinatarios y alta en SIGAT |
| [Estadísticas: Charging Gateway, DPI, SiteSee y Core](manual-tecnico.md#29-estadísticas) | ✅ | 🟡 Core: 79. Los demás sin pedidos en el mes | — |
| [Sitio fuera de servicio](manual-tecnico.md#210-sitio-fuera-de-servicio) | ✅ | ✅ 136 | — |
| [SMSC (consulta web)](manual-tecnico.md#211-smsc-consulta-web) | ✅ | ✅ 276 | — |
| [Tráfico PS 0-30](manual-tecnico.md#212-tráfico-ps-0-30) | ✅ | 🔴 Sin pedidos en el mes | 🔴 Quién genera los CSV de `reportes/` |
| [Subscribers MSOFTX (VLR)](manual-tecnico.md#213-subscribers-msoftx-vlr-y-puerto-2021) | ✅ | 🔴 Sin uso en el portal; el 2021 solo recibe escaneos | 🔴 Quién escribió `vlr/Duplicados` en 07/2026 |
| [Colector EIR y base de IMEI](manual-tecnico.md#214-colector-eir-y-base-de-imei) | ✅ | ✅ Procesos vivos el 03/12 | 🔴 IP de las plataformas en `table_control` |
| [Colector SMSC](manual-tecnico.md#215-colector-smsc) | ✅ | ✅ Procesos vivos el 03/12 | Ídem |
| [Chequeos de celdas y RF](manual-tecnico.md#216-chequeos-de-celdas-núcleo-y-rf) | ✅ | ✅ Logs y planillas del 03/12 | — |
| [MMS](manual-tecnico.md#217-mms) | ✅ | 🟡 Base `core` modificada el 03/12 | 🔴 **Escribe en el HSS viejo y corta sesiones**: confirmar con el área |
| [Voicemail](manual-tecnico.md#218-voicemail) | ✅ | 🔴 Sin evidencia local | 🔴 Correo sin destinatarios |
| [Reportes y disparos de SiteSee](manual-tecnico.md#219-reportes-y-disparos-de-sitesee) | ✅ (lado local) | 🔴 El proceso remoto no se vio | 🔴 Dueño de SiteSee (`10.150.12.173`) |
| [Backend Huawei (Python)](manual-tecnico.md#220-backend-huawei) | ✅ (documento previo) | ✅ | Ver documento previo |
| [Estadísticas SMS (`/estadisticas`)](manual-tecnico.md#221-aplicaciones-heredadas-y-sueltas) | ✅ | 🟡 11 pedidos en el mes | 🔴 Si alguien la usa |
| [SMS silencioso y graylist](manual-tecnico.md#221-aplicaciones-heredadas-y-sueltas) | ✅ | 🔴 Sin pedidos en el mes | 🔴 Quién la llama |
| [FTTH](manual-tecnico.md#221-aplicaciones-heredadas-y-sueltas) | ✅ | 🔴 Sin pedidos ni cron | 🔴 Si sigue vigente |
| [Mantenimiento y FTTH monitor](manual-tecnico.md#221-aplicaciones-heredadas-y-sueltas) | ✅ | 🔴 Sin pedidos | — |
| [Cobertura pública (`cobertura*`)](manual-tecnico.md#221-aplicaciones-heredadas-y-sueltas) | ✅ | 🔴 Sin pedidos | — |
| [Herramientas sueltas (`tools/`)](manual-tecnico.md#222-herramientas-sin-llamador) | ✅ | 🔴 Sin llamador identificado | 🔴 Quién las corre a mano |

---

## Qué falta confirmar

| Tema | Por qué está pendiente | A quién |
|---|---|---|
| Nombres de perfil (`level` 1, 2 y 3) y los permisos que la base asigna por defecto a un usuario nuevo de LDAP | Están en la base `vas` (`celdas.profile` y los valores por defecto de `celdas.user`), que no se consultó | Néstor Cardozo |
| Si la tarea MMS debe seguir modificando el HSS y cortando sesiones MMS | Es una escritura sobre la red cada hora, sin rastro en ningún log local | Área Core y SVA |
| Origen de la única IP que consulta `getue` y de los CSV de `reportes/` | No hay referencia en el código local | Néstor Cardozo / svatool |
| Qué hace SiteSee con los tres disparos | El código está en `10.150.12.173` | Dueño de SiteSee |
| Uso real de VLR, FTTH, Mantenimiento, cobertura, estadísticas SMS, SMS silencioso y `tools/` | Solo existe el archivo o hay tráfico de escáneres | Usuarios del portal |
| Pantallas tal como las ve el usuario | No se abrió el portal: los nombres salen del HTML | Prueba funcional con un usuario |
