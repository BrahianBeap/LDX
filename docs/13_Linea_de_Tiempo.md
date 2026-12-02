# 13 — Línea de tiempo del proyecto

> **Audiencia:** Todo el equipo.
> **Propósito:** Cronología de hitos del proyecto. No es una transcripción de reuniones — es una reconstrucción de los hechos técnicos relevantes en orden temporal.

---

## Hitos completados

### Reunión inicial de instalación
**Fecha:** 🔴 Pendiente de validación (archivo VTT sin fecha en el nombre)
**Referencia:** [`reunion/Llamada con Daniel y 3 personas más.vtt`](../reunion/Llamada%20con%20Daniel%20y%203%20personas%20más.vtt)

| Hito | Estado |
|---|---|
| Instalación de LXD 5.21 en PFR1 (Franco) | ✅ Completado |
| Configuración de storage pool ZFS en /dev/sda6 (315 GB) | ✅ Completado |
| LXD clustering inicializado (PFR1 como primer miembro) | ✅ Completado |
| Instalación de MicroOVN en PFR1 | ✅ Completado |
| Bootstrap del cluster OVN en PFR1 | ✅ Completado |
| Configuración de proxy HTTP en LXD | ✅ Completado |
| Reglas de firewall para acceso de operadores | ✅ Completado |
| Acceso a Web UI verificado por Daniel y Rocío | ✅ Completado |
| Primer contenedor Ubuntu 24.04 creado | ✅ Completado |
| Perfil con cloud-init funcional (apache2 + PHP) | ✅ Completado |
| Primera imagen personalizada creada desde contenedor | ✅ Completado |
| Repositorio LDX inicializado como base de conocimiento | ✅ Completado (2026-06-25) |

---

### Segunda reunión — Implementación (WireGuard, CAR1, proyectos)
**Fecha:** 2026-07-24 (fecha de procesamiento de la reunión; fecha real de la reunión 🔴 pendiente de validación — el archivo VTT no trae fecha en el nombre)
**Referencia:** [`reunion/segunda_reunion LXD _ Implementacion.vtt`](../reunion/segunda_reunion%20LXD%20_%20Implementacion.vtt)

| Hito | Estado |
|---|---|
| Diagnóstico de causa raíz del bloqueo de red OVN entre sitios en Capa 3 | ✅ Completado |
| Decisión: WireGuard como transporte underlay para OVN entre sitios | ✅ Completado — ver [ADR-0006](adr/ADR-0006-wireguard-underlay-ovn-multisitio.md) |
| Malla WireGuard configurada y probada entre PFR1 y CAR1 | ✅ Completado |
| Red OVN funcional entre PFR1 y CAR1 (sobre WireGuard) | ✅ Completado |
| Instalación de LXD y MicroOVN en Carpinelli (CAR1) | ✅ Completado |
| CAR1 unido al cluster LXD (segundo miembro, `database-standby`) | ✅ Completado |
| Renombrado de interfaces de red por MAC (`netplan`) para consistencia entre nodos | ✅ Completado en PFR1 y CAR1 |
| Contenedores gateway de servicios creados (perfil, IPVLAN) en PFR1 y CAR1 | ✅ Creados (`PFR-OSS-GW-SRV`, `CAR-OSS-GW-SRV`) — 🔴 aún **detenidos**, pendientes de activación para producción (verificado en servidor real, ver nota abajo) |
| Contenedor gateway de operación y mantenimiento (salida a proxy) en PFR1 y CAR1 | ✅ Creados (`PFR-GW-OAM`, `CAR-GW-OAM`, proyecto `default`) — 🔴 aún **detenidos**, pendientes de activación |
| Decisión y adopción de proyectos LXD para multi-tenancy | ✅ Completado — ver [ADR-0007](adr/ADR-0007-proyectos-lxd-multitenancy.md) |
| Primer proyecto LXD con límites de recursos creado (ejemplo/demostración) | ✅ Completado |
| `snap refresh --hold` aplicado en PFR1 y CAR1 | ✅ Completado |
| NTP (`systemd-timesyncd`) configurado en hosts y contenedores gateway | ✅ Completado |
| `rsyslog` instalado para reenvío de logs a Loki externo | ✅ Completado y directiva confirmada — ver [05_Configuracion.md](05_Configuracion.md) |
| Documentación técnica migrada a OneNote compartido con el equipo | ✅ Completado |
| Diagrama de arquitectura de networking (dibujo detallado) | 🔴 Pendiente — Norberto Núñez se comprometió a completarlo y convocar una nueva reunión |

> **✅ Verificación en servidor real (`pfr-oss` / PFR1, 2026-07-24):** se confirmó por inspección directa (`lxc cluster list`, `lxc list`, `lxc project list`, `lxc network list`) que `pfr.1` (database-leader) y `car.1` (database-standby) están ambos `ONLINE`; la red `OVN_1` existe y está `CREATED`, con dos contenedores de prueba (`C-PFR-1` 192.168.0.100, `C-CAR-1` 192.168.0.101) **en ejecución** y con conectividad cruzada confirmada entre sitios; el proyecto `PRJ-OSS` existe con sus perfiles y contenedores gateway. Esto eleva de 🟡 inferencia a ✅ hecho confirmado varios de los hitos de esta tabla que hasta ahora dependían solo del relato de la reunión.

---

### Tercera reunión — Arquitectura de exposición de servicios (gateway + balanceador)
**Fecha:** 2026-07-28
**Referencia:** [`reunion/LXD - Configuración FDO.vtt`](../reunion/LXD%20-%20Configuración%20FDO.vtt)

| Hito | Estado |
|---|---|
| Decisión: modelo de gateway + balanceador en dos etapas para exponer servicios (reemplaza la redirección directa a nivel de host) | ✅ Completado — ver [ADR-0008](adr/ADR-0008-gateway-balanceador-dos-etapas.md) |
| Primer contenedor balanceador creado (`PFR-LB`, Apache, IP fija `192.168.0.11`) | ✅ Completado (demostración) |
| Aclaración sobre responsabilidad de replicación de bases de datos (no la gestiona LXD) | ✅ Completado — ver [09_FAQ.md](09_FAQ.md) |
| Exploración de CockroachDB como alternativa a Postgres distribuido | 🟡 Solo exploratorio — sin decisión ni responsable asignado |
| Procedimiento de migración de contenedores entre proyectos LXD (workaround de proxy devices/snapshots) | ✅ Documentado — ver [06_Operacion.md](06_Operacion.md) y [ADR-0007](adr/ADR-0007-proyectos-lxd-multitenancy.md) |
| Diagnóstico de contenedor sin ruta por defecto (balanceador) | ✅ Resuelto en vivo — ver [TRB-011](07_Troubleshooting.md#trb-011) |

> **Nota:** la sintaxis exacta de la regla de firewalld para el reenvío de puertos del gateway hacia el balanceador no quedó completamente confirmada en el audio — ver el pendiente en [ADR-0008](adr/ADR-0008-gateway-balanceador-dos-etapas.md).

---

### Cuarta ronda — Incorporación de Fernando (FDO1) y observabilidad de aplicación (agosto)
**Fecha:** 🔴 Pendiente de validación (archivos VTT sin fecha exacta en el nombre; procesados 2026-08-20). Orden reconstruido por contenido: puente proxy → join WireGuard/LXD/OVN → demostración OSS.
**Referencias:** [`reunion/Llamada con Daniel y 3 personas más_agosto_v1.vtt`](../reunion/Llamada%20con%20Daniel%20y%203%20personas%20más_agosto_v1.vtt), [`_agosto_v2.vtt`](../reunion/Llamada%20con%20Daniel%20y%203%20personas%20más_agosto_v2.vtt), [`Reunión en OSS_agosto_v3.vtt`](../reunion/Reunión%20en%20OSS_agosto_v3.vtt)

| Hito | Estado |
|---|---|
| Puente NAT temporal hacia el proxy SDI para Fernando (mientras se tramita su alta propia) | ✅ Completado — ver [05_Configuracion.md](05_Configuracion.md#puente-nat-temporal-hacia-el-proxy-sdi-para-sitios-sin-autorización-propia) |
| Instalación de LXD/MicroOVN en Fernando (`fdo-oss1`) | ✅ Completado |
| Malla WireGuard extendida a los 3 sitios (Franco, Carpinelli, Fernando) | ✅ Completado — con error de configuración encontrado y corregido en el proceso, ver [TRB-013](07_Troubleshooting.md#trb-013--peer-de-wireguard-mal-configurado-claves-invertidas-o-allowed-ips-demasiado-amplio-bloquea-rutas-entre-sitios) |
| Fernando unido al cluster LXD (tercer miembro) | ✅ Completado |
| Fernando unido al cluster OVN | 🟡 Probablemente completado — ver verificación en vivo del 2026-10-06 abajo. Originalmente 🔴 bloqueado, ver [RIE-013](11_Riesgos.md#rie-013--interfaz-ovn-bloqueada-en-fernando-causa-raíz-no-identificada-posiblemente-resuelto) |
| Hardening de `core.https_address` (IP de gestión específica, no `0.0.0.0`) en los 3 nodos | ✅ Completado — ver [05_Configuracion.md](05_Configuracion.md#dirección-de-escucha-de-la-api-de-lxd-corehttps_address) |
| Servicio NTF (mensajería SMS/email) desplegado en Fernando y Franco, con balanceador embebido en el gateway | ✅ Completado — ver [ADR-0008 — Variante confirmada](adr/ADR-0008-gateway-balanceador-dos-etapas.md#variante-confirmada-balanceador-embebido-en-el-gateway) |
| Bug de migración entre sitios por WireGuard mal configurado (claves invertidas, `allowed-ips` amplio) | 🟡 Corregido en Fernando, pendiente aplicar en Franco |
| Esquema de inventario de servicios acordado con el equipo | ✅ Completado — ver [06_Operacion.md](06_Operacion.md#inventario-de-servicios-alta-de-un-servicio-nuevo) |
| Loki + MinIO propio del proyecto para logs de aplicación | 🟡 En progreso — contenedores creados (`C-Loki-1`, `Minio-1`, `C-Grafana-1`, `C-Colector-1`), ver verificación en vivo del 2026-10-06 abajo. Originalmente planificado, no desplegado — ver [14_Manual_Operativo.md](14_Manual_Operativo.md#logs-de-aplicación-loki--minio-propio-del-proyecto) |

---

### Verificación en vivo del cluster, solo lectura (2026-10-06)

**Qué fue:** no una reunión — un relevamiento por SSH, en modo solo lectura, a los 3 hosts (`pfr-oss`, `car-oss`, `fdo-oss`), a pedido de Elías Alfonzo, para confirmar el estado real del cluster contra lo documentado hasta ahora.
**Referencia:** [`laboratorio/2026-10-06_verificacion-viva-cluster/`](../laboratorio/2026-10-06_verificacion-viva-cluster/).

| Hallazgo | Estado |
|---|---|
| Los 3 nodos (`pfr.1`, `car.1`, `fdo.1`) están `ONLINE` en `lxc cluster list` | ✅ Confirmado — ver [RIE-002](11_Riesgos.md#rie-002--dos-de-tres-nodos-activos-alta-disponibilidad-de-base-de-datos-incompleta-posiblemente-resuelto) |
| Contenedor `FDO-WS-1` (NTF) corriendo en `fdo.1` con IP en la red `OVN_1` | ✅ Confirmado — ver [RIE-013](11_Riesgos.md#rie-013--interfaz-ovn-bloqueada-en-fernando-causa-raíz-no-identificada-posiblemente-resuelto) |
| Causa raíz original del bloqueo de OVN en Fernando (TRB-012) | 🔴 Aún sin confirmar — no se pudo validar el estado interno de MicroOVN (requería password de `sudo`) |
| Contenedores del stack de observabilidad propio (`C-Loki-1`, `Minio-1`, `C-Grafana-1`, `C-Mimir-1`, `C-Colector-1`) creados en `PRJ-OSS` | 🟡 Avance parcial — Loki y el colector están `RUNNING`; Grafana, MinIO y Mimir están `STOPPED`. `Mimir` no estaba documentado en el plan original (solo se mencionaba Loki + MinIO) |
| Contenedor `CAR-KANBOARD` (`STOPPED`, en `car.1`, proyecto `PRJ-OSS`) | 🔴 Sin documentar — no se sabe aún si es un segundo intento de migrar Kanboard al modelo definitivo (gateway + balanceador) o algo distinto. Pendiente de validación con el equipo |

> **Nota:** esta verificación es evidencia directa de comandos (`lxc cluster list`, `lxc list`, etc.), no un relato de reunión — pero no reemplaza la confirmación del equipo sobre *cómo y cuándo* se resolvieron RIE-002/RIE-013, ni sobre qué es `CAR-KANBOARD`.

> **Actualización 2026-10-08:** `CAR-KANBOARD` queda parcialmente aclarado — el usuario confirmó que se creó para un segundo intento de migrar Kanboard, pero "no tiene nada ahora, lo dejamos nada más así por el momento". Sigue sin uso. Ver la migración real de Kanboard (por un camino distinto) en la sección siguiente.

---

### Migración de Kanboard al modelo gateway + balanceador (2026-10-08)

**Qué fue:** trabajo de infraestructura en vivo, a pedido de Elías Alfonzo, para cerrar el pendiente del [ADR-0008](adr/ADR-0008-gateway-balanceador-dos-etapas.md) y retirar el acceso temporal de Kanboard.
**Referencia:** [`laboratorio/2026-10-08_migracion-kanboard-gateway-balanceador/`](../laboratorio/2026-10-08_migracion-kanboard-gateway-balanceador/).

| Hito | Estado |
|---|---|
| Hallazgo: `PFR-GW-SRV` ya tenía Apache embebido sirviendo Loki y NTF desde el 2026-09-18, sin documentar | ✅ Confirmado — ver [ADR-0008 — Actualización](adr/ADR-0008-gateway-balanceador-dos-etapas.md#actualización--migración-de-kanboard-2026-10-08) |
| Intento de ruteo por path (`/kanboard`) | 🔴 Falló — Kanboard no soporta subpath, redirige todo a `/`. Patrón documentado en [05_Configuracion.md](05_Configuracion.md#apps-sin-soporte-de-subpath-detrás-del-balanceador) |
| Intento de puerto dedicado (8080 vía forward-port) | 🔴 Bloqueado — funciona a nivel del gateway, pero un firewall corporativo intermedio no deja pasar el puerto desde la red del usuario |
| Solución final: Kanboard en la raíz del gateway (`http://10.143.11.8/`), con `/kanboard` y `/kamboard` como alias de redirect | ✅ Completado y validado por el usuario |
| Retiro del acceso temporal (`10.143.11.228:8080`) — dispositivo `web-lan` | ✅ Completado |
| Retiro del acceso temporal — reglas de firewall del host (zona `work`) | 🟡 Reportado como aplicado por el usuario, no verificado de forma independiente (requiere root, cuenta sin privilegio) |
| Loki y NTF verificados sin verse afectados | ✅ Confirmado |

---

### HTTPS para Kanboard con el certificado compartido (2026-10-09)

**Qué fue:** trabajo de infraestructura en vivo, continuación directa de la migración del día anterior, para exponer Kanboard por HTTPS sin pedir un certificado nuevo.
**Referencia:** [`laboratorio/2026-10-09_https-kanboard-certificado-compartido/`](../laboratorio/2026-10-09_https-kanboard-certificado-compartido/).

| Hito | Estado |
|---|---|
| Verificación: no hay DNS configurado para ninguna de las 3 IPs de servicio de los gateways, ni para el nombre del certificado existente | ✅ Confirmado (`NXDOMAIN` en los 4 casos) |
| Verificación: certificado ya existe, idéntico (mismo hash) en los 3 gateways, sin SAN | ✅ Confirmado |
| Primer intento (`SSLVerifyClient none` dentro de `<Location>`, relajando el default `require` del vhost) | 🔴 Falló en tiempo real (sintaxis válida, pero sigue pidiendo certificado) — documentado en [05_Configuracion.md](05_Configuracion.md#mtls-opcional-por-defecto-obligatorio-solo-en-rutas-específicas) |
| Fix: vhost en `SSLVerifyClient optional`, `/ntf` sube a `require` explícito | ✅ Completado y validado — Kanboard HTTPS sin certificado, NTF sigue protegido |
| Puerto 80 redirige a HTTPS para Kanboard (Loki queda intacto en HTTP) | ✅ Completado y validado |

---

### Alta de VulnApp NG en PRJ-OSS (2026-10-09)

**Qué fue:** instalación de una aplicación nueva (reemplazo de un sistema legacy de inventario de hosts/vulnerabilidades) en dos contenedores en Franco, sin alta disponibilidad (decisión tomada en el repositorio de la aplicación, no en este). Precedida por una investigación de factibilidad solo lectura (10 y luego 19 preguntas puntuales sobre el estado del cluster, sin crear nada).
**Referencia:** [`laboratorio/2026-10-09_alta-vulnapp-ng/`](../laboratorio/2026-10-09_alta-vulnapp-ng/).

| Hito | Estado |
|---|---|
| Perfiles, contenedores (`PFR-VULNAPP-DB`, `PFR-VULNAPP-APP`) y 4 reglas nuevas en `ACL-OVN-1` | ✅ Completado |
| Instalación de PostgreSQL 18 y restauración del dump de producción | 🔴 Falló la primera vez (secuencia vinculada a columna, ver [TRB-014](07_Troubleshooting.md#trb-014--no-se-puede-reasignar-el-dueño-de-una-secuencia-vinculada-a-una-columna-serial-o-identity)) → ✅ Corregido por el equipo de la aplicación y validado ("19 tablas coinciden con produccion") |
| Instalación de la aplicación (Gunicorn) | 🔴 Falló la primera vez (permisos en `uploads/`, ver [TRB-016](07_Troubleshooting.md#trb-016--permissionerror-al-crear-una-carpeta-propia-de-la-aplicación-dentro-de-un-árbol-de-solo-lectura-para-su-grupo)) → ✅ Corregido y validado |
| Publicación en `PFR-GW-SRV` (`/vulnapp`) | 🔴 Primer intento rechazado por Apache (`mod_headers` no habilitado, ver [TRB-015](07_Troubleshooting.md#trb-015--requestheader-falla-con-invalid-command-porque-mod_headers-no-está-habilitado)) → ✅ Habilitado el módulo, validado en loopback y desde afuera del contenedor; Kanboard/Loki/NTF sin cambios |
| Snapshot programado de `PFR-VULNAPP-DB` (mismo patrón que Kanboard: cada 6h, retiene 7 días) | ✅ Completado |
| Carga diaria de datos desde la API de SDI | ✅ Operativa el 04/11 — `systemd` timer diario (05:00), primera carga real aplicada. Diagnóstico (doble NAT + `invalid_api_key`) en [RIE-015 en 11_Riesgos.md](11_Riesgos.md#rie-015--conectividad-de-vulnapp-ng-hacia-la-api-de-sdi-bloqueada) |
| Documentación de `ACL-OVN-1` (previamente no documentada en este repositorio) | ✅ Completado — ver [05_Configuracion.md](05_Configuracion.md#firewall-de-la-red-ovn_1-lxc-network-acl) |

### Alta de `PFR-GW-SRV` en el inventario Jerure (2026-10-12 → 2026-10-16)

**Qué fue:** relevamiento técnico de solo lectura del gateway de Franco para cargar el alta en Ciberseguridad (Jerure, tema 447) y agregar su IP al activo `fr-oss` (tema 939).
**Referencia:** [`laboratorio/2026-10-12_alta-jerure-pfr-gw-srv/`](../laboratorio/2026-10-12_alta-jerure-pfr-gw-srv/).

| Hito | Estado |
|---|---|
| Relevamiento: IP propia (ipvlan L2), servicios, puertos, DNS, backup | ✅ Completado 2026-10-12 |
| Ticket #1076134 (agregar `10.143.11.8` al activo `fr-oss`) | ✅ Resuelto 2026-10-16 |
| Ticket #1076072 (alta de servidor virtual) | 🟡 En "Verificación Acceso SDI a Activo": la prueba por SSH de SDI falló por diseño, ver [TRB-018](07_Troubleshooting.md#trb-018--la-verificación-de-acceso-de-sdi-por-ssh-a-la-ip-de-servicio-de-un-gateway-falla-con-connection-refused) |

### Tratamiento del escaneo Nessus y Etapa 1 de los gateways (2026-10-16)

**Qué fue:** tratamiento de las 13 detecciones del escaneo Nessus de `10.143.11.8` y `10.143.11.228`, y preparación de CAR y FDO para publicar Kanboard y VulnApp NG como PFR (requisito del DNS compartido).
**Referencia:** [`laboratorio/2026-10-16_hardening-gateways-nessus/`](../laboratorio/2026-10-16_hardening-gateways-nessus/).

| Hito | Estado |
|---|---|
| Bloqueo de ICMP timestamp en los 3 gateways (Nessus 10114) | ✅ Completado |
| Bloqueo de `/web.config` en PFR-GW-SRV (Nessus 121479) | ✅ Completado (200 → 403, resto de rutas sin cambios) |
| Etapa 1: ACL, Gunicorn y `mod_headers` para que CAR/FDO publiquen VulnApp NG | ✅ Completado |
| Certificados TLS de gateways y de LXD (Nessus 51192/57582/45411) | 🟡 Pendiente, ver [RIE-019](11_Riesgos.md#rie-019--certificados-tls-no-confiables-y-configuración-tls-heredada-en-gateways-y-hosts) |
| Métricas de LXD sin autenticación (hallazgo propio) | 🔴 Pendiente, ver [RIE-018](11_Riesgos.md#rie-018--métricas-de-lxd-sin-autenticación) |
| Etapa 2: `LB.conf` de CAR y FDO | ✅ Completado 2026-11-02 (re-verificado en vivo 2026-11-26), ver [RIE-020](11_Riesgos.md#rie-020--gateways-de-car-y-fdo-no-homogéneos-con-pfr-bloquean-el-dns-compartido) |

### Reuniones con Norberto Núñez sobre inventario, DNS, certificado y recursos (2026-10-16 y 2026-10-24)

**Referencias:** `reunion/2026-10-16_llamada-marcos-norberto-inventario-dns-certificado.vtt` y `reunion/2026-10-24_llamada-daniel-norberto-recursos-s3-certificado-ntf.vtt`.

| Tema | Qué se definió | Dónde quedó documentado |
|---|---|---|
| Inventario en Jerure | Cada aplicación se inventaría con IP de servicio del gateway + 443 + URL, no con la IP del contenedor | [06_Operacion.md](06_Operacion.md#inventario-hacia-ciberseguridad-jerure-ip-de-servicio--puerto--url) |
| DNS | Nombre compartido por round-robin, con nombres propios por sitio para clientes con restricción de ruta (Comap → Fernando) | [ADR-0009](adr/ADR-0009-dns-fqdn-compartido-y-nombres-por-sitio.md) |
| Kanboard/VulnApp desde CAR y FDO | Validado: los otros gateways llevan a Franco (por proxy interno) | [ADR-0009](adr/ADR-0009-dns-fqdn-compartido-y-nombres-por-sitio.md) |
| Certificado | Lo entrega Seguridad y lo instala el equipo. **Coordinar con Daniel Medina (Tembiapó → NTF por Fernando) antes del reload** | [RIE-019](11_Riesgos.md#rie-019--certificados-tls-no-confiables-y-configuración-tls-heredada-en-gateways-y-hosts) |
| Operación de contenedores | Procedimiento estándar `lxc file push/pull` + `lxc exec -n` (también para Seguridad) | [05_Configuracion.md](05_Configuracion.md#procedimiento-estándar-para-operar-contenedores-norberto-núñez-2026-10-16) |
| Infrawork y ADM-TECH | Migrar a contenedores en los 3 sitios, arrancando con 1 CPU y ajustando por uso real. **FileRoom (~800 GB) se queda en tec-calidad05** hasta tener capacidad | Esta línea de tiempo |
| Bases de datos | Se habilita centralizarlas en el servidor de Norberto (asignado a SDA); Marcos pidió a Marta reservar esa capacidad en el presupuesto del año próximo. Norberto habilitó ahí un servicio **S3** (bucket ya creado, credenciales en PasswordSafe) | Esta línea de tiempo |

### Llamada con Norberto Núñez sobre el correo saliente de los contenedores (2026-10-29)

**Referencia:** `reunion/2026-10-29_llamada-norberto-envio-correo-ntf.srt`. 🟡 La fecha se tomó del archivo, no de la grabación.

| Tema | Qué se definió | Dónde quedó documentado |
|---|---|---|
| Correo de los sistemas | No se pide un servidor de correo nuevo: se usa el **módulo de email de NTF**. Cada sistema define su remitente en la llamada a la API | [ADR-0010](adr/ADR-0010-envio-correo-sistemas-via-ntf.md), [03_Componentes.md](03_Componentes.md#ntf-servicio-de-notificaciones-sms-y-email) |
| Prueba en vivo | Llegó un correo HTML con adjunto a casillas internas, después de agregar una ruta y una regla de ACL hacia el Exchange `10.150.49.103:25` | [05_Configuracion.md](05_Configuracion.md#firewall-de-la-red-ovn_1-lxc-network-acl) (🔴 verificar persistencia) |
| Avisos de Outlook | Alias sin `@` (corregido) y adjuntos con tipo MIME genérico | [TRB-020](07_Troubleshooting.md#trb-020--outlook-marca-los-correos-de-ntf-como-posible-phishing), [TRB-021](07_Troubleshooting.md#trb-021--outlook-bloquea-el-adjunto-de-un-correo-enviado-por-ntf) |
| Destinatarios externos | El Exchange ya no hace relay: hay que pedir el relay SMTP de Seguridad por ticket (Abel Díaz o Nico indican el tema de ayuda) | [RIE-023](11_Riesgos.md#rie-023--correo-de-los-sistemas-sin-relay-hacia-destinatarios-externos), [TRB-022](07_Troubleshooting.md#trb-022--los-correos-de-ntf-a-destinatarios-externos-no-llegan) |
| Inventario del correo saliente | 🟡 Opinión de Norberto: un servicio saliente no se inventaría como servicio (eso es para puertos que escuchan); sí cuenta la IP de origen. Elías lo va a consultar igual | Esta línea de tiempo |
| Certificados en los gateways | 🟡 Propuesta de Norberto, no aplicada: dos `VirtualHost` 443. Uno con el certificado autofirmado, solo para servicios internos de OSS que validan al cliente (Tembiapó → NTF), y otro con el certificado oficial para los servicios públicos. El 80 se mantiene por Loki | Esta línea de tiempo (a evaluar contra el modelo actual de [05_Configuracion.md](05_Configuracion.md#mtls-opcional-por-defecto-obligatorio-solo-en-rutas-específicas)) |
| DNS | 🔴 En la llamada se dijo que el nombre apunta a Fernando. [PENDIENTES.md](../PENDIENTES.md) registra que apunta solo a `10.143.11.8` (Franco). Confirmar con `nslookup oss.personal.com.py` | — |

---

## Hitos pendientes (próximos pasos)

### Corto plazo — Tercer miembro del cluster (Fernando / FDO1)

> Referencia: [04_Instalacion.md](04_Instalacion.md) y bitácora real de ejecución en [`laboratorio/2026-07-25_incorporacion-sitio-fdo1/bitacora.md`](../laboratorio/2026-07-25_incorporacion-sitio-fdo1/bitacora.md).

| Acción | Nodo | Estado |
|---|---|---|
| Solicitar/confirmar interfaz de red dedicada a servicio en FDO1 | FDO1 | ✅ Completado |
| Configurar malla WireGuard entre FDO1 y los sitios existentes | FDO1 | ✅ Completado (con corrección de configuración en el camino, ver [TRB-013](07_Troubleshooting.md#trb-013--peer-de-wireguard-mal-configurado-claves-invertidas-o-allowed-ips-demasiado-amplio-bloquea-rutas-entre-sitios)) |
| Instalar LXD y MicroOVN en Fernando | FDO1 | ✅ Completado |
| Unir FDO1 al cluster LXD (join token) | FDO1 | ✅ Completado |
| Unir FDO1 al cluster OVN — completaría el quórum de HA de la base de datos | FDO1 | 🟡 Probablemente completado — ver [verificación en vivo del 2026-10-06](#verificación-en-vivo-del-cluster-solo-lectura-2026-10-06). Originalmente 🔴 bloqueado, ver [RIE-013](11_Riesgos.md#rie-013--interfaz-ovn-bloqueada-en-fernando-causa-raíz-no-identificada-posiblemente-resuelto) |
| Aplicar en Franco la misma corrección de WireGuard ya aplicada en Fernando | Franco | 🔴 Pendiente |
| Crear contenedor gateway de servicios en FDO1 | FDO1 | ✅ Completado — `FDO-GW-SRV` visto `RUNNING` en la [verificación en vivo del 2026-10-06](#verificación-en-vivo-del-cluster-solo-lectura-2026-10-06) |

---

### Corto plazo — Consolidación de lo implementado

| Acción | Responsable | Estado |
|---|---|---|
| Persistir configuración de IP de WireGuard en `netplan` (PFR1 y CAR1) | Norberto Núñez | ✅ Completado — ver [RIE-001b en 11_Riesgos.md](11_Riesgos.md) |
| Completar y compartir diagrama de arquitectura de networking | Norberto Núñez | 🔴 Pendiente |
| Gestionar alta de servicio del puerto 8444 (gestión LXD) para CAR1 | Marcos Casco | 🔴 Pendiente — ver [RIE-009 en 11_Riesgos.md](11_Riesgos.md) |
| Enviar diagrama de red a Roberto de Paula / equipo SVA para apoyo de diseño | Marcos Casco | 🔴 Pendiente |
| Definir política estándar de límites de recursos por proyecto LXD | Equipo técnico | 🔴 Pendiente — ver [ADR-0007](adr/ADR-0007-proyectos-lxd-multitenancy.md) |
| Continuar la sesión de arquitectura de exposición de servicios (esbozar versión práctica) | Norberto Núñez | 🔴 Pendiente — acordado para el día siguiente de la reunión, ver [ADR-0008](adr/ADR-0008-gateway-balanceador-dos-etapas.md) |
| Completar el inventario de IP + puerto + servicio para cada servicio nuevo expuesto (esquema ya acordado, ver [06_Operacion.md](06_Operacion.md#inventario-de-servicios-alta-de-un-servicio-nuevo)) | Elías Alfonzo / equipo | 🔴 Pendiente — carga de datos en curso |
| Retirar la redirección directa a nivel de host (esquema inicial de Kanboard) una vez migrado al modelo gateway + balanceador | Elías Alfonzo | ✅ Completado 2026-10-08 — ver [ADR-0008 — Actualización](adr/ADR-0008-gateway-balanceador-dos-etapas.md#actualización--migración-de-kanboard-2026-10-08) y [`laboratorio/2026-10-08_migracion-kanboard-gateway-balanceador/`](../laboratorio/2026-10-08_migracion-kanboard-gateway-balanceador/) |
| Investigar opciones de base de datos con alta disponibilidad/replicación nativa (incluye CockroachDB) | Sin asignar | 🟡 Solo sugerido, sin dueño ni fecha |
| Usar Loki también para monitorear los balanceadores (escribiendo su log a syslog y leyéndolo desde Loki) | Sin asignar | 🟡 Idea de Marcos Casco, confirmada como viable por Norberto Núñez en la reunión, sin tarea concreta ni fecha — ver `reunion/2026-10_llamada-abel-balanceadores-ntf-loki.vtt` (min. ~42:19) |
| Etapa 2: homogeneizar los `LB.conf` de CAR-GW-SRV y FDO-GW-SRV con el de PFR | Elías Alfonzo + Norberto Núñez | ✅ Completado 2026-11-02 (re-verificado en vivo 2026-11-26), ver [RIE-020](11_Riesgos.md#rie-020--gateways-de-car-y-fdo-no-homogéneos-con-pfr-bloquean-el-dns-compartido) |
| Pedir el DNS `oss.personal.com.py` hacia los 3 gateways | Elías Alfonzo | ✅ El DNS ya resuelve a las 3 IP (ver RIE-020). Próximo paso acordado el 2026-11-26: una VIP dedicada en el balanceador de Sistemas en lugar del round-robin, para que el acceso por VPN/SDP sea un solo permiso (ver [ADR-0011](adr/ADR-0011-vip-dedicada-oss-balanceador-sistemas.md)). Antes dependía de la Etapa 2, ver los requisitos previos en [02_Arquitectura.md](02_Arquitectura.md#nombre-de-dominio-compartido-entre-sitios-fqdn--dns-round-robin) |
| VIP dedicada para `oss.personal.com.py`: pedir la IP a Da Silva, configurarla en el balanceador de Sistemas (TCP pasante), abrir firewall balanceador → 3 nodos al 443, apuntar el DNS e inventariar con Seguridad | Elías Alfonzo + Rocío Duarte, con Sistemas y Seguridad (Maximiliano Romero, Abel Díaz) | ⏸️ Postergada el 2026-12-02. Ver [ADR-0011](adr/ADR-0011-vip-dedicada-oss-balanceador-sistemas.md#postergación-2026-12-02) |
| Sumar `192.168.91.117` y `10.11.11.12` (443 y 80) al servicio ADM-TECH-OSS (ticket #1083324) por ticket genérico de Seguridad | Elías Alfonzo, con Seguridad | 🟡 Pedido en el ticket #1101649 (2026-12-02), abierto. Gateways verificados el 2026-12-02 (200, HSTS y 302 en los 3) |
| Contenedor del módulo Oxígeno (Néstor Cardozo) con alcance a los nodos Huawei | Elías Alfonzo + Néstor Cardozo | 🟡 Camino probado el 2026-11-27: `FDO-GW-OAM` + regla en `ACL-OVN-1` + rutas. Falta crear el contenedor en `fdo.1` y aplicar el esquema, ver [`laboratorio/2026-11-27_alcance-oxigeno-huawei/`](../laboratorio/2026-11-27_alcance-oxigeno-huawei/README.md) |
| Activar autenticación de métricas de LXD | Elías Alfonzo + Observabilidad | 🔴 Pendiente, ver [RIE-018](11_Riesgos.md#rie-018--métricas-de-lxd-sin-autenticación) |
| Snapshots programados para los 3 gateways | Elías Alfonzo | 🔴 Pendiente, ver [RIE-021](11_Riesgos.md#rie-021--pfr-gw-srv-sin-snapshots-ni-backup) |
| Avisar al mantenedor del paquete de VulnApp NG que `02_instalar_app.sh` debe generar `--forwarded-allow-ips` con los 3 gateways | Elías Alfonzo | 🔴 Pendiente, ver [05_Configuracion.md](05_Configuracion.md#proxies-de-confianza-en-gunicorn---forwarded-allow-ips-vulnapp-ng) |
| Coordinar con Daniel Medina (Tembiapó) la ventana de cambio de certificado | Elías Alfonzo + Daniel Medina | 🔴 Pendiente — antes de instalar el certificado del ticket #1078719 |
| Contenedores de Infrawork y ADM-TECH en los 3 sitios (1 CPU inicial) | Elías Alfonzo | 🔴 Pendiente — FileRoom queda fuera del clúster |
| Centralizar bases de datos del área en el servidor de Norberto y usar su servicio S3 | Elías Alfonzo + Norberto Núñez | 🟡 Habilitado, sin iniciar |
| Prueba de envío de SMS por NTF desde Infrawork | Elías Alfonzo + Daniel Medina | 🔴 Pendiente — falta el OK de un tercero (Norberto revisa el correo) |
| Pedir acceso al relay SMTP de Seguridad para el correo de NTF a destinatarios externos | Elías Alfonzo (Norberto revisa el ticket) | 🔴 Pendiente — ver [RIE-023](11_Riesgos.md#rie-023--correo-de-los-sistemas-sin-relay-hacia-destinatarios-externos) |
| Servidor de correo entrante para permisos de ingreso a sitios (Postfix/Exim, puerto 25 con TLS) | Norberto Núñez | 🟡 Propuesto y aprobado por Marcos Casco para alojar en el clúster (segundo entregable) |
| Contenedor con Docker para OSRM (cálculo de rutas de técnicos) | Sin asignar | 🟡 Pedido de Marcos Casco; requiere `security.nesting` y evaluar RAM |
| Acceso SSH al NCE (`10.147.8.2:22`) desde los gateways — ticket #1089314 (Rocío Duarte, 06/11), cerrado por Seguridad el 11/11 como "ruteo, no firewall" probando solo FDO | Elías Alfonzo + Rocío Duarte | ✅ FDO resuelto 2026-11-12 (ruta persistente). 🔴 PFR y CAR siguen sin alcance (único gateway VRRP, descarte aguas arriba): confirmar con Rocío si la colecta corre desde los 3 sitios y, si sí, reabrir con la evidencia de [TRB-024](07_Troubleshooting.md#trb-024--un-gateway-de-servicios-no-alcanza-una-red-corporativa-timeout-o-net-unreachable-y-seguridad-responde-que-no-es-firewall) y corregir el origen de Carpinelli (`.117`, no `.112`) |
| Reboot controlado de `FDO-GW-SRV` para demostrar la persistencia de las rutas | Elías Alfonzo | 🔴 Pendiente — ver [RIE-024](11_Riesgos.md#rie-024--rutas-agregadas-a-mano-en-los-gateways-no-persistentes) |
| Rotar la community SNMP expuesta en el historial de `FDO-GW-SRV` y confirmar dueño de las rutas `10.12.151.30` y `10.150.58.126` | Elías Alfonzo | 🔴 Pendiente — ver [RIE-024](11_Riesgos.md#rie-024--rutas-agregadas-a-mano-en-los-gateways-no-persistentes) |

---

### Mediano plazo — Infraestructura física

> Trabajo de herrería/cableado en azotea.

| Acción | Ventana | Contacto | Estado |
|---|---|---|---|
| Instalación física en azotea | Lunes-martes, 08:00–18:00 | Ramiro (director), José Enciso (CDE) | 🔴 Pendiente |

---

### Mediano plazo — Migración de servicios

| Acción | Prioridad | Estado |
|---|---|---|
| Migrar InfraFileRoom (~800 GB) de CentOS 7 a LXD | Alta | 🔴 Pendiente |
| Definir plan de migración de otros servicios CentOS 7 | Media | 🔴 Pendiente |
| Onboarding de equipos adicionales (CCR, OMC, AIT/transporte) usando proyectos LXD dedicados | Media | 🔴 Pendiente — ver [ADR-0007](adr/ADR-0007-proyectos-lxd-multitenancy.md) |

---

### Largo plazo

| Acción | Estado |
|---|---|
| Solicitar nuevo servidor para un sitio adicional (a través de Roberto de Paula) | 🔴 Pendiente |
| Evaluar sitios adicionales fuera de los 3 iniciales (candidatos mencionados: IT, Ciudad del Este) | 🟡 Planificación abierta, sin compromiso de fecha |
| Automatizar la configuración de la malla WireGuard antes de escalar a más sitios | 🔴 Pendiente — ver [RIE-001c en 11_Riesgos.md](11_Riesgos.md) |
| Configurar VPN para acceso remoto a la Web UI | 🔴 Pendiente |
| Documentar todos los servicios migrados | 🔴 Pendiente |
| Establecer procedimientos de DR (Disaster Recovery) | 🔴 Pendiente |

---

## Dependencias entre hitos

```
FDO1: interfaz de servicio dedicada ──► Malla WireGuard PFR1↔CAR1↔FDO1 ──► microovn cluster join
                                                                                    │
                                                                                    ▼
                                                              Tercer miembro del cluster
                                                              (quórum de HA de base de datos)
                                                                                    │
                                                                                    ▼
                                                    Contenedor gateway de servicios en FDO1

Persistir config. WireGuard en netplan (PFR1, CAR1) ──► Enlace inter-sitio resiliente a reinicios

Proyecto LXD con límites definidos ──► Onboarding de equipos adicionales (CCR, OMC, AIT)
```

> **Nota:** A diferencia de la primera reunión (donde se asumía que la red OVN dependía de habilitar una VLAN 411 compartida entre sitios), el modelo actual desacopla la conectividad inter-sitio (resuelta con WireGuard) de la VLAN local de cada sitio. Ver [ADR-0006](adr/ADR-0006-wireguard-underlay-ovn-multisitio.md).

---

## Documentos relacionados

| Tema | Documento |
|---|---|
| Estado actual del cluster | [00_Resumen_Ejecutivo.md](00_Resumen_Ejecutivo.md) |
| Procedimiento de instalación para nuevos nodos | [04_Instalacion.md](04_Instalacion.md) |
| Riesgos actuales | [11_Riesgos.md](11_Riesgos.md) |
| Decisión sobre OVN vs alternativas | [10_Decisiones.md](10_Decisiones.md) |
| Decisión sobre WireGuard como underlay | [ADR-0006](adr/ADR-0006-wireguard-underlay-ovn-multisitio.md) |
| Decisión sobre proyectos LXD | [ADR-0007](adr/ADR-0007-proyectos-lxd-multitenancy.md) |
| Decisión sobre gateway + balanceador | [ADR-0008](adr/ADR-0008-gateway-balanceador-dos-etapas.md) |
