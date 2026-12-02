# 11 — Riesgos identificados

> **Audiencia:** Ingenieros de infraestructura, SRE, gestores técnicos.
> **Propósito:** Catálogo de riesgos técnicos, operativos y de seguridad identificados durante la instalación inicial.

---

## RIE-001 — Red OVN no funcional entre sitios *(✅ Resuelto para PFR1↔CAR1, parcialmente vigente para FDO1)*

| Campo | Detalle |
|---|---|
| **Descripción** | La red OVN que conecta contenedores entre sitios geográficos no estaba operativa |
| **Causa raíz** | El túnel de datos nativo de OVN, viajando directamente sobre la red corporativa, es bloqueado por un elemento de red intermedio entre sitios en Capa 3 separada (confirmado en dos implementaciones independientes, con un año de diferencia) — **no** era, como se asumió originalmente, la falta de una interfaz VLAN 411 |
| **Impacto** | Los contenedores de distintos nodos del cluster no podían comunicarse entre sí |
| **Severidad** | Alta (mientras estuvo sin resolver) — bloqueaba la propuesta de valor principal del cluster |
| **Solución aplicada** | WireGuard como capa de transporte underlay cifrada entre sitios, con el túnel de OVN corriendo por encima. Ver [ADR-0006](adr/ADR-0006-wireguard-underlay-ovn-multisitio.md) |
| **Estado actual** | ✅ Resuelto y verificado entre PFR1 y CAR1 — confirmado de forma independiente por inspección directa del servidor real el 2026-07-24 (`lxc network list` muestra `OVN_1` `CREATED`, con contenedores de prueba `C-PFR-1`/`C-CAR-1` en ejecución en ambos sitios). 🔴 Pendiente repetir el procedimiento para FDO1 cuando se incorpore al cluster |
| **Responsable** | Norberto Núñez |

---

## RIE-001b — Configuración de WireGuard no persistida (riesgo de pérdida del enlace inter-sitio) *(✅ Resuelto)*

| Campo | Detalle |
|---|---|
| **Descripción** | Durante la reunión, la dirección IP de la interfaz WireGuard en PFR1 y CAR1 se había configurado manualmente (`ip addr add`), sin persistirla en `netplan` |
| **Causa** | Falta de tiempo para completar la configuración persistente durante la demostración |
| **Impacto (mientras estuvo vigente)** | Si el host se reiniciaba, la interfaz WireGuard perdía su IP y el enlace entre sitios (y por lo tanto la red OVN entre ellos) quedaba caído hasta reconfigurar manualmente |
| **Severidad** | Alta (mientras estuvo sin resolver) |
| **Estado actual** | ✅ Resuelto — confirmado en [`onenote/Clúster-OSS/Clúster/Netplan.md`](../onenote/Clúster-OSS/Clúster/Netplan.md): tanto PFR1 como CAR1 tienen el túnel `wg0` (dirección IP, clave privada, puerto, peer y rutas) definido dentro de `/etc/netplan/00-installer-config.yaml` como bloque `tunnels:`, y aplicado con `netplan try`. Esto sí sobrevive un reinicio |
| **Responsable** | Norberto Núñez |

---

## RIE-001c — Configuración manual de la malla WireGuard no escala automáticamente

| Campo | Detalle |
|---|---|
| **Descripción** | WireGuard no tiene plano de control ni base de datos distribuida — cada nuevo sitio que se agregue al cluster requiere generar claves nuevas y modificar manualmente la configuración de **todos** los nodos existentes |
| **Causa** | Es una limitación de diseño de WireGuard (por eso se eligió: simplicidad), aceptada como compromiso al tomar la decisión — ver [ADR-0006](adr/ADR-0006-wireguard-underlay-ovn-multisitio.md) |
| **Impacto** | A medida que se sumen más sitios (FDO1, y potencialmente IT y Ciudad del Este), el esfuerzo de configuración manual crece de forma cuadrática y aumenta la probabilidad de errores de configuración (claves, rutas) |
| **Severidad** | Media — manejable con pocos sitios, se vuelve relevante a partir de 4-5 sitios |
| **Mitigación actual** | Ninguna — proceso manual documentado en [04_Instalacion.md](04_Instalacion.md) |
| **Acción requerida** | Evaluar automatización (script o herramienta de gestión de configuración) antes de escalar a más de 3-4 sitios |
| **Responsable** | Norberto Núñez |

---

## RIE-002 — Dos de tres nodos activos (alta disponibilidad de base de datos incompleta) *(🟡 posiblemente resuelto)*

| Campo | Detalle |
|---|---|
| **Descripción** | PFR1 y CAR1 están instalados y forman parte del cluster (roles `database-leader` y `database-standby`). Falta un tercer miembro para completar el quórum de alta disponibilidad de la base de datos distribuida (Dqlite) |
| **Causa** | FDO1 (Fernando) está pendiente de instalación |
| **Impacto** | Si PFR1 o CAR1 fallan, el cluster puede seguir operando con el nodo restante pero **sin margen de tolerancia a una segunda falla**. El quórum de escritura pleno recién se alcanza con 3 miembros |
| **Severidad** | Media-Alta — mejoró respecto del estado de un solo nodo, pero la HA real sigue incompleta |
| **Mitigación actual** | Backup de VM en VMware (solicitar a SBA/AIT); gestión posible desde cualquiera de los dos nodos activos gracias a la base de datos replicada |
| **Acción requerida** | Instalar LXD en FDO1 y agregarlo al cluster. Ver [04_Instalacion.md](04_Instalacion.md) |
| **Responsable** | Norberto Núñez + equipo técnico |

> **Actualización 2026-10-06 (verificación en vivo, solo lectura, por SSH a los 3 hosts):** ✅ `lxc cluster list` muestra los 3 miembros (`pfr.1` database-leader, `car.1` y `fdo.1` database) en estado `ONLINE` — el tercer miembro del quórum ya está incorporado. 🟡 Esto sugiere que este riesgo está resuelto, pero no fue confirmado formalmente con el equipo/Norberto Núñez (quién lo completó, cuándo). Ver el detalle de la verificación en [`laboratorio/2026-10-06_verificacion-viva-cluster/`](../laboratorio/2026-10-06_verificacion-viva-cluster/).

---

## RIE-003 — Proxy HTTP temporal con dependencia externa *(parcialmente vigente)*

| Campo | Detalle |
|---|---|
| **Descripción** | Los contenedores acceden a internet via proxy HTTP corporativo, habilitado temporalmente por el equipo de seguridad |
| **Causa** | En sitios sin OVN funcional se sigue usando el dispositivo proxy LXD por contenedor como workaround. En PFR1 y CAR1 (con OVN ya funcional) el workaround se reemplazó por un contenedor gateway dedicado de operación y mantenimiento — ver [05_Configuracion.md](05_Configuracion.md) — pero la dependencia del proxy corporativo en sí sigue existiendo |
| **Impacto** | Si el equipo de seguridad deshabilita el proxy, los contenedores pierden acceso a internet (no pueden instalar paquetes). La duración del permiso no fue confirmada |
| **Severidad** | Media |
| **Mitigación actual** | Nicolás (seguridad) habilitó el proxy en PFR1/CAR1. Marcos debe confirmar si es permanente. Para FDO1, mientras no tiene autorización propia, se implementó un puente NAT temporal que reutiliza el permiso de Franco — ver [05_Configuracion.md — Puente NAT temporal hacia el proxy SDI](05_Configuracion.md#puente-nat-temporal-hacia-el-proxy-sdi-para-sitios-sin-autorización-propia) |
| **Acción requerida** | Confirmar con Nicolás la permanencia del acceso al proxy para PFR1/CAR1, y tramitar el alta propia de FDO1 para poder desmontar el puente NAT temporal (ver rollback en 05_Configuracion.md). Repetir el patrón de gateway de operación y mantenimiento en FDO1 cuando se incorpore |
| **Responsable** | Marcos Casco → Nicolás |

---

## RIE-004 — InfraFileRoom en CentOS 7 (EOL)

| Campo | Detalle |
|---|---|
| **Descripción** | InfraFileRoom (~800 GB de datos) sigue corriendo en CentOS 7, que está en End of Life |
| **Causa** | La migración al cluster LXD no ha comenzado |
| **Impacto** | Sin parches de seguridad. Cualquier vulnerabilidad en CentOS 7 o sus paquetes queda expuesta indefinidamente. |
| **Severidad** | Alta — riesgo de seguridad y cumplimiento activo |
| **Mitigación actual** | Ninguna técnica. El proyecto LXD es la mitigación planificada. |
| **Acción requerida** | Definir plan y fecha de migración de InfraFileRoom al cluster LXD |
| **Responsable** | Marcos Casco + equipo técnico |

---

## RIE-005 — Acceso a Web UI solo desde red local

| Campo | Detalle |
|---|---|
| **Descripción** | La Web UI de LXD solo es accesible desde la red interna. No hay acceso remoto via VPN. |
| **Causa** | VPN no configurada para este servicio |
| **Impacto** | Los operadores que no estén en la red local no pueden administrar el cluster |
| **Severidad** | Media |
| **Mitigación actual** | Los operadores deben trabajar desde la red interna |
| **Acción requerida** | Evaluar y configurar acceso VPN para operadores remotos |
| **Responsable** | Pendiente de asignar |

---

## RIE-006 — Sin política de backup documentada

| Campo | Detalle |
|---|---|
| **Descripción** | No existe una política formal de backup para los contenedores ni para las VMs |
| **Causa** | El proyecto está en fase inicial de instalación |
| **Impacto** | En caso de pérdida de datos (falla de disco, error humano), puede no haber punto de restauración |
| **Severidad** | Media-Alta |
| **Mitigación actual** | Norberto sugirió: (1) exportar imágenes localmente, (2) pedir backup de VM a SBA/AIT |
| **Acción requerida** | Solicitar formalmente backup de VMs a SBA/AIT. Definir frecuencia y retención. Ver [06_Operacion.md](06_Operacion.md). |

> **Actualización 2026-10-08:** ✅ Primer caso concreto resuelto — Kanboard tiene ahora snapshot automático (LXD nativo, cada 6h, expiración 7 días) + copia cruzada a otro sitio (`car.1`), probado de punta a punta incluyendo arranque de la copia y verificación de que sirve la aplicación correctamente. Ver [`laboratorio/2026-10-08_backup-dr-kanboard/`](../laboratorio/2026-10-08_backup-dr-kanboard/). 🔴 **Sigue pendiente:** este riesgo es a nivel de todo el cluster (VMs, otros contenedores) — Kanboard es solo el primer servicio cubierto, no una solución general. Además, la automatización de la copia cruzada para Kanboard específicamente quedó bloqueada por falta de `cron`/`Linger` en el host `pfr-oss` — requiere una acción puntual de alguien con acceso root (`apt-get install cron` o `loginctl enable-linger`).
| **Responsable** | Marcos Casco → SBA/AIT |

---

## RIE-007 — IP de proxy HTTP sin confirmar *(✅ Resuelto)*

| Campo | Detalle |
|---|---|
| **Descripción** | Durante la reunión hubo confusión entre `31.100` y `32.x.x.x` al mencionar de memoria la IP del proxy HTTP corporativo |
| **Impacto (mientras estuvo vigente)** | Si la IP configurada era incorrecta, los contenedores no podían acceder a internet |
| **Severidad** | Baja (detectable fácilmente) |
| **Estado actual** | ✅ Confirmado: `10.150.32.100:3128` (alias interno "proxy SDI"). Ver [`onenote/Clúster-OSS/Clúster/Proxy.md`](../onenote/Clúster-OSS/Clúster/Proxy.md) y [05_Configuracion.md](05_Configuracion.md) |
| **Responsable** | Equipo técnico → Nicolás |

---

## RIE-008 — IPs de operadores en firewall sin validar *(✅ Resuelto)*

| Campo | Detalle |
|---|---|
| **Descripción** | Las IPs de los operadores (Daniel, Rocío) agregadas al firewall habían sido capturadas parcialmente durante la reunión (la transcripción VTT no capturó las IPs completas) |
| **Impacto (mientras estuvo vigente)** | Si las IPs del firewall eran incorrectas, los operadores no podían acceder a la Web UI |
| **Severidad** | Baja |
| **Estado actual** | ✅ Confirmadas las 4 IPs (Norberto, Rocío, Daniel, Elías) — ver [04_Instalacion.md — Paso 6](04_Instalacion.md) y [`onenote/Clúster-OSS/Clúster/Firewall.md`](../onenote/Clúster-OSS/Clúster/Firewall.md). El riesgo estructural de fondo (reglas por IP individual en lugar de por identidad/VPN) sigue siendo una limitación de diseño — ver recomendación A-08 en [15_Revision_Arquitectonica.md](15_Revision_Arquitectonica.md) |
| **Responsable** | Equipo técnico |

---

## RIE-009 — Puerto de gestión de LXD en CAR1 sin alta de servicio formal

| Campo | Detalle |
|---|---|
| **Descripción** | El servidor CAR1 ya está inventariado y reconocido por la VPN corporativa, pero el puerto específico de gestión de LXD (8444) todavía no fue dado de alta como servicio ante el equipo de seguridad |
| **Causa** | El proceso de alta de servicio para CAR1 se inicia recién después de completar la instalación técnica (a diferencia de Franco, donde ya se completó) |
| **Impacto** | Mientras no se complete el alta, el acceso remoto (VPN) al puerto 8444 de CAR1 puede no estar habilitado para todos los operadores que lo necesiten |
| **Severidad** | Baja — mitigado porque el cluster se puede gestionar desde cualquier miembro con acceso habilitado (ver nota de mitigación abajo) |
| **Mitigación actual** | El cluster LXD se puede gestionar desde **cualquier nodo miembro** (CLI o Web UI), porque la base de datos se replica entre todos. No depender de un único nodo para la gestión reduce el impacto de que un nodo puntual no tenga su puerto declarado |
| **Acción requerida** | Marcos Casco debe gestionar el alta de servicio del puerto 8444 para CAR1 ante el equipo de seguridad |
| **Responsable** | Marcos Casco |

> **Nota — consulta de Marcos Casco sobre declarabilidad de IPs:** durante la reunión se preguntó si el rango IP de gestión de Carpinelli podía declararse sin problema ante seguridad. Norberto Núñez respondió que, siempre que la IP esté bien inventariada y declarada como servicio por las vías correspondientes, no debería haber problema — y que, en el peor caso de que un nodo puntual no pudiera inventariarse, el cluster sigue siendo gestionable desde los demás miembros gracias a la base de datos distribuida. Esta respuesta se documenta como mitigación de este riesgo, no como una garantía formal de seguridad — 🔴 pendiente de confirmación explícita por el equipo de seguridad.

---

## RIE-010 — Arranque más lento en Ubuntu 26.04 LTS por causa no identificada

| Campo | Detalle |
|---|---|
| **Descripción** | Durante la reunión, Norberto Núñez notó que un contenedor con Ubuntu 26.04 LTS tardaba más en completar su arranque/`cloud-init` que uno equivalente en Ubuntu 24.04 LTS |
| **Causa** | 🔴 **No identificada con precisión.** Norberto mencionó al pasar un servicio nuevo relacionado con "console" como posible responsable, pero explícitamente no supo confirmar cuál era exactamente ("no sé cuál es exactamente") |
| **Impacto** | Contenedores creados desde imágenes de Ubuntu 26.04 LTS pueden tardar más de lo esperado en estar listos — riesgo de falsos negativos si se verifica `cloud-init status` demasiado pronto |
| **Severidad** | Baja — no bloquea el trabajo, pero puede generar confusión operativa si no se conoce de antemano |
| **Mitigación actual** | Usar `cloud-init status --wait` en lugar de una sola verificación puntual, para no asumir una falla antes de que el arranque termine |
| **Acción requerida** | Investigar la causa raíz exacta (posible candidato: un servicio systemd nuevo en 26.04 relacionado con la consola) la próxima vez que se cree un contenedor con esta versión |
| **Responsable** | Norberto Núñez |

---

## RIE-011 — Sesiones del balanceador sin replicar (failover puede desloguear usuarios)

| Campo | Detalle |
|---|---|
| **Descripción** | El estado de sesión de los servicios web publicados detrás del contenedor balanceador (Apache, ver [ADR-0008](adr/ADR-0008-gateway-balanceador-dos-etapas.md)) se guarda en archivos temporales locales del contenedor, no en un almacén compartido |
| **Causa** | Todavía no se implementó un mecanismo de sesiones compartidas/replicadas entre las instancias balanceadas |
| **Impacto** | Si ocurre un failover (el balanceador redirige tráfico a otra instancia, o el contenedor se reinicia), los usuarios con sesión activa quedan deslogueados |
| **Severidad** | Media — no bloquea la operación normal, pero degrada la experiencia en cada evento de failover |
| **Mitigación actual** | Ninguna |
| **Acción requerida** | Evaluar un mecanismo de sesiones compartidas (ej. almacén de sesiones centralizado) para los servicios detrás del balanceador. Identificado explícitamente por el equipo como "desafiante" — 🔴 sin propuesta técnica concreta todavía |
| **Responsable** | Pendiente de asignar |

---

## RIE-012 — Sin estrategia definida de réplica/centralización de base de datos entre los 3 sitios

| Campo | Detalle |
|---|---|
| **Descripción** | No hay una decisión tomada sobre cómo replicar o centralizar las bases de datos de aplicación (no la base de datos interna del cluster LXD/Dqlite, que ya se replica — ver RIE-002) entre los servicios de los 3 sitios |
| **Causa** | Tema identificado como pendiente de investigación durante una reunión de trabajo, sin desarrollo posterior. La responsabilidad de la replicación es de quien diseña cada servicio, no de LXD — ver [09_FAQ.md](09_FAQ.md#sobre-exposición-de-servicios-y-bases-de-datos) — pero falta la definición concreta para los servicios que sí requieran alta disponibilidad multi-sitio |
| **Impacto** | Sin definición, cada servicio nuevo puede terminar con una estrategia de datos distinta e inconsistente entre sitios, dificultando la alta disponibilidad real a nivel de aplicación |
| **Severidad** | Media — no bloquea el trabajo actual, pero condiciona el diseño de cualquier servicio con estado que se despliegue en más de un sitio |
| **Mitigación actual** | Ninguna |
| **Acción requerida** | Investigar y definir una estrategia (ej. réplica maestro-réplica, centralización en un único sitio) antes de desplegar el primer servicio con datos que requiera alta disponibilidad multi-sitio |
| **Responsable** | Pendiente de asignar |

---

## RIE-013 — Interfaz OVN bloqueada en Fernando, causa raíz no identificada *(🟡 posiblemente resuelto)*

| Campo | Detalle |
|---|---|
| **Descripción** | Tras unir Fernando (FDO1) al cluster OVN, la interfaz `OVN_1` no levanta en ese nodo, aunque todos los servicios de MicroOVN aparecen `running`. Ver diagnóstico completo en [TRB-012 en 07_Troubleshooting.md](07_Troubleshooting.md#trb-012) |
| **Causa** | 🔴 No identificada. Hipótesis sin confirmar: estado inconsistente en la base de datos de OVN, posiblemente de un primer intento de join fallido |
| **Impacto** | Fernando no puede alojar contenedores conectados a la red OVN del cluster — bloquea completar la incorporación del tercer sitio y, con ella, el quórum pleno de alta disponibilidad (ver [RIE-002](#rie-002--dos-de-tres-nodos-activos-alta-disponibilidad-de-base-de-datos-incompleta)) |
| **Severidad** | Alta — bloqueante activo para completar la incorporación de FDO1 |
| **Mitigación actual** | Ninguna. Franco y Carpinelli siguen operando con OVN funcional entre ambos |
| **Acción requerida** | Continuar el diagnóstico (sesión siguiente): confirmar o descartar la hipótesis de estado inconsistente; si se confirma, remover a Fernando del cluster OVN y volver a unirlo desde cero |
| **Responsable** | Norberto Núñez |

> 🟡 **Actualización (reunión OSS, agosto):** se encontró y corrigió un error de configuración de WireGuard en Fernando (claves de peer invertidas, `allowed-ips` demasiado amplio — ver [TRB-013](07_Troubleshooting.md#trb-013--peer-de-wireguard-mal-configurado-claves-invertidas-o-allowed-ips-demasiado-amplio-bloquea-rutas-entre-sitios)) que produce exactamente el síntoma de este riesgo. Es una hipótesis razonable, no confirmada, que sea la misma causa raíz — falta re-verificar si la interfaz OVN de Fernando levanta correctamente ahora que ese error de WireGuard está corregido.

> **Actualización 2026-10-06 (verificación en vivo, solo lectura, por SSH a los 3 hosts):** ✅ Se observó el contenedor de aplicación `FDO-WS-1` **corriendo en `fdo.1`** con IP `192.168.0.110` en la red `OVN_1` (proyecto `PRJ-OSS`) — evidencia directa de que Fernando sí puede alojar contenedores conectados a OVN. 🟡 Esto es consistente con la hipótesis de la nota anterior: lo más probable es que la corrección del bug de WireGuard (TRB-013) haya resuelto también este bloqueo de OVN, ya que ambos dependen del mismo transporte underlay entre sitios. 🔴 Pero esto sigue sin confirmarse explícitamente — no se pudo revisar el estado interno de MicroOVN (`microovn status` requirió una contraseña de `sudo` que la cuenta de la verificación no tiene), y nadie del equipo lo validó formalmente. Pendiente de confirmar con Norberto Núñez antes de cerrar este riesgo y [TRB-012](07_Troubleshooting.md#trb-012) como resueltos. Ver el detalle completo en [`laboratorio/2026-10-06_verificacion-viva-cluster/`](../laboratorio/2026-10-06_verificacion-viva-cluster/).

---

## RIE-014 — Overcommit de memoria sin alerta entre perfiles LXD

| Campo | Detalle |
|---|---|
| **Descripción** | LXD permite que la suma de `limits.memory` de todos los perfiles/instancias de un nodo supere la memoria RAM física del host, sin advertencia — ej. un servidor con 16 GB físicos con 20 instancias a 2 GB cada una (40 GB asignados) |
| **Causa** | Comportamiento por diseño de LXD: los límites de un perfil son un techo por instancia, no una reserva garantizada ni una validación contra la capacidad total del host |
| **Impacto** | Mientras el uso real de memoria de las instancias esté por debajo de la capacidad física, no hay problema. Si el uso real se acerca o supera la RAM física del host, puede degradar el rendimiento del nodo o forzar al kernel a matar procesos (OOM) de forma impredecible |
| **Severidad** | Media — no es un problema activo, pero crece con cada instancia nueva sin que LXD avise |
| **Mitigación actual** | Ninguna automática. Revisión manual de la suma de `limits.memory` de los perfiles activos en cada nodo |
| **Acción requerida** | Antes de asignar un perfil nuevo, verificar manualmente que la suma de memoria de todos los perfiles activos en ese nodo no supere la RAM física disponible. Evaluar a futuro alguna forma de alerta o límite agregado por nodo |
| **Responsable** | Equipo técnico |

---

## RIE-015 — Conectividad de VulnApp NG hacia la API de SDI bloqueada

> **✅ RESUELTO el 2026-11-04.** Se conserva la ficha por el valor del diagnóstico. Ver *Causa* y *Avance*.

| Campo | Detalle |
|---|---|
| **Descripción** | ✅ **Resuelto el 04/11.** El contenedor `PFR-VULNAPP-APP` (`192.168.0.14`) ya **consume** la API de SDI (`10.150.58.116:443`) y ejecuta su carga diaria de datos. Estuvo bloqueado hasta el 04/11: primero por firewall corporativo (`No route to host`), después por un `403` de la API. Se conserva la ficha por el valor del diagnóstico (doble NAT + validación de IP del lado de SDI) |
| **Causa** | ✅ Confirmada, en dos capas. **(1) Firewall corporativo** — era el `No route to host`; resuelto con el ticket #1083155 (aprobado y validado el 02/11). **(2) La API de SDI validaba la key contra una IP de origen incorrecta.** Hay **doble NAT**: el contenedor (`192.168.0.14`) sale por el gateway OAM `PFR-GW-OAM` con `masquerade` a `10.231.193.114`, y un **segundo NAT corporativo** lo traduce a la IP de gestión del host `fr-oss`, de modo que **la API recibe las peticiones como `10.143.11.228`**. SDI tenía la key asociada a la **IP interna del contenedor (`192.168.0.14`)** — que la API nunca ve —, por eso devolvía `invalid_api_key` → `403`. El log de la API (`clientIp: 10.143.11.228`, `event: invalid_api_key`) fue lo que lo reveló. Se resolvió cuando SDI asoció la key a **`10.143.11.228`**, la IP real que figura en su log |
| **Impacto** | VulnApp NG no puede ejecutar su carga diaria de datos desde SDI — queda instalada y accesible, pero sin la función que la hace útil día a día |
| **Severidad** | Media-Alta (histórica) — ✅ **resuelta el 04/11**; la carga diaria quedó operativa |
| **Mitigación actual** | ✅ Ya no aplica. El servicio `vulnapp-sdi.service`/`.timer` está instalado y el **timer activo** (carga diaria 05:00). Primera carga real aplicada el 04/11 (importación id=39). Corre con `SDI_VERIFY_TLS=0` hasta que SDI renueve el certificado de `ciberseg3` |
| **Acción requerida** | ✅ Completado el 04/11: SDI asoció la key a `10.143.11.228`, se instaló el servicio, se hizo la primera carga real y se activó el timer diario. **Pendientes menores:** (1) pedir a SDI la **renovación del certificado** de `ciberseg3` (vencido el 29/08/2026, CN sin SAN) para reactivar la validación TLS (`SDI_VERIFY_TLS=1`); (2) corregir el `DeprecationWarning` de `datetime.utcnow()` en `cargar_api_sdi.py:151`; (3) bug menor del runbook `03_instalar_carga.sh`: hace `chown root:postgres` sobre `/etc/vulnapp/sdi.env`, pero el grupo `postgres` no existe en este contenedor (debe ser `root:www-data 640`) |
| **Responsable** | Elías Alfonzo (clúster) + Ciberseguridad/SDI (Abel). ✅ Resuelto el 04/11 vía #1086592 (reabierto con la corrección) |
| **Avance** | 2026-10-26: nueva prueba de solo lectura. DNS resuelve `ciberseg3.sis.personal.net.py` → `10.150.58.116`. La ACL `ACL-OVN-1` ya permite `192.168.0.14 → 10.150.58.116 tcp/443`. La conexión se rechaza (`No route to host`) igual desde el contenedor, los 3 GW-OAM y los hosts `pfr-oss` y `fdo-oss1`: **falta firewall corporativo**. Se pidió en Jerure **#1083155** (Alta de Permisos Firewall-17): origen `fr-oss` `10.143.11.228`, `car-oss` `192.168.91.116`, `FDO-OSS` `10.150.32.101` (IP de gestión de los hosts, ver [02_Arquitectura.md](02_Arquitectura.md#ip-que-ve-el-firewall-corporativo-entrada-y-salida)); destino servicio `TCP/443 (ciberseg3)` `10.150.58.116:443`; aplicación `608 PLATAFORMA-LXD-OSS`; **vence el 31/05/2027**. 2026-10-30: sigue igual. `No route to host` (errno 113) desde el contenedor, `PFR-GW-OAM` y el host `pfr-oss` (`10.143.11.228`). El mismo contenedor sí conecta a `10.150.49.41:443`, por la misma salida, así que el corte está en el firewall corporativo y solo para este destino. 2026-11-02: **firewall aprobado y validado de punta a punta** (ticket #1083155 Resuelto). Se probó desde las 3 IP de gestión (`fr-oss`, `car-oss`, `FDO-OSS`) y desde el propio contenedor `PFR-VULNAPP-APP`: DNS resuelve, el TCP/TLS al `10.150.58.116:443` abre y la API responde — el `No route to host` desapareció. En el ensayo de carga (`ejecutar_carga_lxd.sh --ensayo`, con `SDI_VERIFY_TLS=0` por el certificado vencido) la API devuelve **HTTP 403 en `/api/vulnerabilidades`**. Se verificó por hash SHA-256 que la API key cargada en NG es **idéntica** a la que usa `tec-calidad05` (`10.129.2.165`) y le funciona: el 403 ocurre solo desde la IP del clúster → **autorización por IP de origen del lado de la API de SDI**, pedida a Ciberseguridad/SDI en el ticket genérico **#1086592** (02/11). 2026-11-04: **causa raíz confirmada con evidencia propia.** Abel cerró **#1086592 como Resuelto** (03/11: "se dio el acceso al servicio, keys compartidas por otro medio"), entregando **una API key por IP** (`fr-oss`, `car-oss`, `FDO-OSS`). Cargada la key de `fr-oss` en `/etc/vulnapp/sdi.env` (permisos corregidos a `root:www-data 640` — el grupo `postgres` que asume el runbook **no existe** en este contenedor — bug de `03_instalar_carga.sh` a corregir), el ensayo **sigue en 403**. Al revisar el ruteo se encontró la causa: el contenedor `PFR-VULNAPP-APP` (`192.168.0.14`) enruta el destino `10.150.0.0/16` (donde vive la API) por una **ruta estática vía `192.168.0.6` = `PFR-GW-OAM`**, no por su default ni por las IP de gestión de los hosts. `PFR-GW-OAM` tiene `eth1 192.168.0.6` (lado OVN) y `eth0 10.231.193.114` (lado OAM corporativo), con `masquerade` de salida. Un `tcpdump` en `PFR-GW-OAM eth0` mientras el contenedor consulta la API muestra el SYN **`10.231.193.114 → 10.150.58.116:443`**, handshake TCP/TLS completo, y recién ahí el `403` de la aplicación. **La API ve origen `10.231.193.114`, no las 3 IP de gestión habilitadas** → por eso da 403 con cualquier key. Corrobora el diagnóstico que el **login AD (OAuth)** de VulnApp NG, adm-tech y Kanboard — mismos contenedores, misma salida de red — funciona sin problema: ese flujo es **entrante** (redirect al app) y autentica por `client_id`/`client_secret`, **no por IP de origen**; si el 403 fuera un bloqueo de red general, el login AD también fallaría en los tres. Se verificó además que el egress **no es por nodo sino por ruta estática por contenedor**: VulnApp enruta `10.150.0.0/16` vía `192.168.0.6` (PFR-GW-OAM → `10.231.193.114`), mientras otros contenedores usan otro gateway (ej. `FDO-WS-1` → `192.168.0.2` = CAR-GW-SRV). Como la ruta de VulnApp apunta al gateway **por IP**, su salida se mantiene en `10.231.193.114` aunque el contenedor cambie de nodo, mientras no se cambien ni la ruta ni la IP del gateway; por eso, **mientras VulnApp viva solo en pfr, basta con autorizar esa única IP**. Para contingencia (instancias en los 3 nodos) la salida sería `10.231.193.114` (pfr), `10.231.193.180` (car) y `10.231.193.107` (fdo), todas en `10.231.193.0/24` — ver *Acción requerida*. Pendiente (04/11): se pidió a Abel **reabrir #1086592** y se le pasó la corrección. 2026-11-04 (cierre): con el log de la API en vivo (Abel) se encontró la causa **real**, distinta a la hipótesis de `10.231.193.114`. El log mostró `clientIp: 10.143.11.228` con `event: invalid_api_key`: hay un **segundo NAT corporativo** que traduce la salida del gateway OAM (`10.231.193.114`) a la IP de gestión del host `fr-oss`, así que **la API recibe las peticiones como `10.143.11.228`** — y SDI tenía la key validando contra la **IP interna del contenedor (`192.168.0.14`)**, que la API nunca ve. Se verificó la key por hash SHA-256 (idéntica a la registrada, para descartar que estuviera mal). Al reasociar SDI la key a `10.143.11.228`, el endpoint devolvió **HTTP 200** (6/6 pedidos). **Resolución completa:** se instaló el servicio (`03_instalar_carga.sh`), se ejecutó la **primera carga real** (`systemctl start vulnapp-sdi`, importación **id=39**: 180 hosts nuevos, 2891 actualizados, 2224 vulnerabilidades nuevas, 30498 actualizadas, 58 tickets; respaldo previo `pg_dump` en `/var/backups/vulnapp/`), y se **activó el timer diario** (`--activar`, próxima corrida 05:00). **Lección:** ante `403`/`invalid_api_key` desde una red con NAT, lo primero a pedir es **qué IP de origen ve el log del servicio**; perseguir IP intermedias (gestión, OAM, interna del contenedor) hace perder tiempo porque ninguna es necesariamente la que la API recibe |

> **Advertencia:** el permiso del ticket #1083155 vence el **31/05/2027**. Pedir la renovación antes de esa fecha; si vence, la carga diaria de VulnApp NG se corta sin aviso.

Ver el detalle de la prueba realizada en [`laboratorio/2026-10-09_alta-vulnapp-ng/bitacora.md`](../laboratorio/2026-10-09_alta-vulnapp-ng/bitacora.md#7-alcance-hacia-sdi-y-hacia-la-pasarela-de-sms-sin-ejecutar-03_instalar_cargash).

---

## RIE-016 — Acceso temporal del escáner de vulnerabilidades por lista de IPs, sin fecha de retiro

| Campo | Detalle |
|---|---|
| **Descripción** | Norberto Núñez habilitó manualmente, por IP de origen, el acceso del escáner de vulnerabilidades del equipo de seguridad (mencionado en la reunión como "Nexus" — 🟡 probablemente Nessus/Tenable Nexus, no confirmado el producto exacto) hacia la infraestructura que administra, mientras el equipo de seguridad completa su propio proceso de inventario y solicitud de permisos |
| **Causa** | Fuente: `reunion/2026-10_llamada-abel-balanceadores-ntf-loki.vtt` (min. ~42:45-43:25). Es una solución puente: habilitar por IP evita bloquear el escaneo mientras se tramita el acceso "formal" (por VPN) para el equipo de seguridad |
| **Impacto** | Mientras esta regla exista, un acceso por IP (más amplio o menos trazable que un acceso nominal por VPN) queda abierto indefinidamente si nadie se acuerda de retirarlo — mismo patrón de riesgo que [RIE-003](#rie-003--proxy-http-temporal-con-dependencia-externa-parcialmente-vigente) (accesos "temporales" sin fecha de vencimiento) |
| **Severidad** | Baja — es un acceso deliberado y acordado, no un hallazgo de seguridad por sí solo, pero sin dueño ni fecha de revisión documentados |
| **Mitigación actual** | Ninguna más allá de la palabra de Norberto: *"una vez que todo esté resuelto... hay que tratarme desde acá y desde allá y ahí sacamos nomás ya esos filtros"* |
| **Acción requerida** | Una vez que el equipo de seguridad complete su inventario y tenga acceso por VPN, coordinar con Norberto Núñez el retiro explícito de las reglas de IP temporales para el escáner |
| **Responsable** | Marcos Casco (seguridad) → Norberto Núñez |

---

## RIE-017 — 3 contenedores con `limits.memory` de 1 GiB ya usaron swap

| Campo | Detalle |
|---|---|
| **Descripción** | Al verificar la capacidad del cluster (ver [`laboratorio/2026-10-10_capacidad-cluster/`](../laboratorio/2026-10-10_capacidad-cluster/)), 3 contenedores con `limits.memory: 1GiB` mostraron uso de swap distinto de cero en `lxc info --resources`: `CAR-GW-OAM` (71.18 MiB), `FDO-GW-SRV` (24.48 MiB), `FDO-WS-1` (24.53 MiB) |
| **Causa** | Distinto del overcommit de [RIE-014](#rie-014--overcommit-de-memoria-sin-alerta-entre-perfiles-lxd) (que es sobre la suma entre contenedores superando la RAM del host): acá el límite **individual** de cada uno de estos 3 contenedores parece quedar justo para su carga real, al punto de haber usado swap en algún momento |
| **Impacto** | Ninguno activo todavía — los 3 contenedores siguen `RUNNING` y respondiendo. Si la carga sigue creciendo, el swap degrada el rendimiento (es mucho más lento que la RAM) antes de que el límite llegue a bloquear al contenedor |
| **Severidad** | Baja — señal temprana, no una falla |
| **Mitigación actual** | Ninguna |
| **Acción requerida** | Subir `limits.memory` de estos 3 contenedores (ej. de 1 GiB a 2 GiB) antes de agregarles más carga o de migrar sistemas nuevos a los mismos sitios (Carpinelli, Fernando) |
| **Responsable** | Pendiente de asignar |

---

## RIE-018 — Métricas de LXD sin autenticación

| Campo | Detalle |
|---|---|
| **Descripción** | ✅ Verificado en vivo el 2026-10-16: `core.metrics_authentication = false`. El endpoint `https://10.143.11.228:8555/1.0/metrics` entrega las métricas del nodo (nombres de contenedores; uso de CPU, RAM, disco y red) a cualquiera que llegue al puerto, sin certificado |
| **Causa** | Configuración inicial del endpoint (ver [05_Configuracion.md — Endpoint de métricas](05_Configuracion.md#endpoint-de-métricas-prometheus-de-lxd)). La protección depende solo del firewall del host |
| **Impacto** | Exposición de información del clúster (inventario de servicios y consumo) a cualquier IP habilitada en el firewall, incluido el escáner de vulnerabilidades ([RIE-016](#rie-016--acceso-temporal-del-escáner-de-vulnerabilidades-por-lista-de-ips-sin-fecha-de-retiro)), que efectivamente llegó al puerto 8555 en el escaneo del 16/10. Desde la red corporativa general el puerto no responde (filtrado) |
| **Severidad** | Media |
| **Mitigación actual** | Firewall del host. 🔴 No se pudo auditar la regla exacta: `alfonzel_opr` no tiene sudo sin contraseña en `pfr-oss` |
| **Acción requerida** | 1) Confirmar con Observabilidad quién recolecta las métricas (Prometheus o Grafana Alloy). 2) Registrar el certificado del recolector en LXD. 3) `lxc config set core.metrics_authentication true`. Activarlo sin el paso 2 corta la recolección sin aviso |
| **Responsable** | Elías Alfonzo, con Observabilidad |

---

## RIE-019 — Certificados TLS no confiables y configuración TLS heredada en gateways y hosts

| Campo | Detalle |
|---|---|
| **Descripción** | El escaneo Nessus del 16/10/2026 informó 11 detecciones de certificado (criticidad media): en `10.143.11.8:443`, el certificado del gateway está emitido por `AutoridadOSS`, una CA interna autofirmada; en `10.143.11.228:8443/8444/8555`, LXD usa su certificado propio (`O=LXD/CN=root@pfr-oss`). Además, el `LB.conf` de los 3 gateways declara `SSLCipherSuite ALL:!ADH:!EXPORT56:RC4+RSA:+HIGH:+MEDIUM:+LOW:+SSLv2:+EXP`, que habilita explícitamente cifrados débiles |
| **Causa** | El certificado compartido de los gateways se generó con una CA propia y sin SAN (ver [ADR-0008](adr/ADR-0008-gateway-balanceador-dos-etapas.md)). LXD genera su propio certificado por diseño: la confianza se basa en registrar explícitamente ese certificado, no en una CA. La línea de cifrados es heredada |
| **Impacto** | Navegadores y escáneres no confían en los servicios web publicados. En LXD no hay debilidad real del cifrado. Los cifrados débiles hoy no se pueden negociar con la OpenSSL de Ubuntu 26.04, pero quedarían habilitados ante un cambio de librería |
| **Severidad** | Baja (VulnApp los clasificó P7) |
| **Mitigación actual** | Acceso a rutas sensibles (`/ntf`, `/loki`) restringido por IP y certificado de cliente; LXD solo opera con certificados registrados |
| **Avance** | 2026-10-16: pedido el certificado (ticket #1078719) y cargada la aceptación de riesgo en Gestión de Vulnerabilidades (revisión 16/11/2026). 2026-10-24: Norberto Núñez y Daniel Medina advierten que **Tembiapó consume NTF por Fernando (`10.11.11.12`) confiando hoy en el certificado de `AutoridadOSS`**. El cambio de certificado tiene que coordinarse con Daniel Medina y Marcos Casco antes del reload; después, Tembiapó pasa a HTTPS estándar sin configuración especial. 2026-10-22: Natalia Cardozo cerró el ticket #1078719 y entregó un certificado **Let's Encrypt** para `oss.personal.com.py` (SAN incluido, vence 2027-01-20). Verificado el 2026-10-26: cadena válida y clave correspondiente. **2026-10-26: instalado en los 3 gateways**, junto con `SSLCipherSuite HIGH:!aNULL:!MD5:!RC4` y `SSLProtocol -all +TLSv1.2 +TLSv1.3`. Antes se ajustó Tembiapó (`ntf-ca.crt`) y se verificó con SMS real antes y después. Los 6 hallazgos de certificado de los 3 gateways se informaron como **RESUELTO** en el ticket 778 **#1083298** (2026-10-26); queda su cierre por Seguridad y la baja en el próximo escaneo. La parte de LXD (8443/8444/8555) sigue con su aceptación aparte. Ver [`laboratorio/2026-10-26_certificado-lets-encrypt/`](../laboratorio/2026-10-26_certificado-lets-encrypt/) y [RIE-022](#rie-022--certificado-lets-encrypt-de-90-días-sin-renovación-automática) |
| **Acción requerida** | Gateways: certificado de la CA corporativa con SAN + DNS `oss.personal.com.py`, en los 3 a la vez y en una ventana coordinada con Tembiapó; en el mismo cambio, reemplazar la línea de cifrados por `HIGH:!aNULL:!MD5:!RC4` y agregar `SSLProtocol -all +TLSv1.2 +TLSv1.3`. LXD: formalizar la aceptación de riesgo con Seguridad |
| **Responsable** | Elías Alfonzo, con Ciberseguridad |

---

## RIE-020 — Gateways de CAR y FDO no homogéneos con PFR: bloquean el DNS compartido

| Campo | Detalle |
|---|---|
| **Descripción** | ✅ Verificado el 2026-10-16: CAR-GW-SRV y FDO-GW-SRV exigen certificado de cliente para todo el sitio, apuntan Kanboard a `CAR-kanboard-1` (inexistente) y no publican VulnApp NG. CAR además hace proxy de `/` por HTTP sin cifrar hacia `PFR-KANBOARD-DR` (detenido). Detalle en [`laboratorio/2026-10-16_hardening-gateways-nessus/`](../laboratorio/2026-10-16_hardening-gateways-nessus/) |
| **Causa** | Solo PFR-GW-SRV se fue actualizando a medida que se publicaron Kanboard y VulnApp NG |
| **Impacto** | Si se pide el DNS round-robin `oss.personal.com.py` hacia los 3 gateways (ver [02_Arquitectura.md](02_Arquitectura.md#nombre-de-dominio-compartido-entre-sitios-fqdn--dns-round-robin)), **2 de cada 3 accesos fallarían** (error de certificado o backend detenido) |
| **Severidad** | ✅ Resuelto para portal, Kanboard, VulnApp NG y ADM-TECH de desarrollo el 2026-11-02 |
| **Mitigación actual** | ✅ Etapa 2 aplicada en CAR y FDO el 2026-11-02, con SMS real de Tembiapó y Grafana verificados. El DNS ya tiene las 3 IP. Ver [`laboratorio/2026-11-02_etapa2-homogeneizar-gateways/`](../laboratorio/2026-11-02_etapa2-homogeneizar-gateways/README.md) |
| **Verificación 2026-11-26** | En vivo: los 3 `LB.conf` iguales (`optional` en el vhost, `none` en `/`, `require` solo en `/ntf`). PFR y CAR responden igual desde `pfr-oss`. FDO responde igual probado desde el propio `FDO-GW-SRV`; desde `pfr-oss` (10.143.11.228) la IP 10.11.11.12 no es alcanzable (timeout de red, no del gateway) |
| **Acción requerida** | Probar el ingreso con AD por navegador en CAR y FDO. `/kanboard-prueba` queda solo en PFR por decisión: es una ruta de prueba con acceso por IP |
| **Responsable** | Elías Alfonzo, con Norberto Núñez |

---

## RIE-021 — `PFR-GW-SRV` sin snapshots ni backup

| Campo | Detalle |
|---|---|
| **Descripción** | ✅ Verificado el 2026-10-12: `PFR-GW-SRV` no tiene `snapshots.schedule`/`snapshots.expiry` ni ningún snapshot. Kanboard y VulnApp NG sí tienen snapshots cada 6 horas. 🔴 No verificado todavía en CAR-GW-SRV ni FDO-GW-SRV |
| **Causa** | El perfil del gateway nunca incluyó política de snapshots |
| **Impacto** | Ante una corrupción o un cambio mal aplicado (por ejemplo en `LB.conf` o firewalld), no hay punto de restauración. Habría que reconstruir a mano la configuración que publica Kanboard, VulnApp NG, NTF y Loki |
| **Severidad** | Media |
| **Mitigación actual** | Backups manuales puntuales antes de cada cambio (ej. `/root/LB.conf.bak-20261016`) y la documentación de este repositorio |
| **Acción requerida** | Definir `snapshots.schedule`/`snapshots.expiry` para los 3 gateways, con el mismo criterio que Kanboard (ver [06_Operacion.md](06_Operacion.md)) |
| **Responsable** | Elías Alfonzo |

---

## RIE-022 — Certificado Let's Encrypt de 90 días sin renovación automática

| Campo | Detalle |
|---|---|
| **Descripción** | ✅ El certificado de `oss.personal.com.py` entregado en el ticket #1078719 es de Let's Encrypt y vence el **2027-01-20** (90 días). Los gateways no tienen un proceso que lo renueve: Ciberseguridad lo emite y el equipo lo instala a mano |
| **Causa** | Let's Encrypt emite certificados de 90 días por diseño, pensado para renovación automática (ACME). Acá la emisión está centralizada en Ciberseguridad y los gateways no tienen salida a Let's Encrypt |
| **Impacto** | Si vence sin reemplazo, todos los accesos a `https://oss.personal.com.py/` (Kanboard, VulnApp NG, NTF de Tembiapó) fallan por certificado vencido en los 3 sitios a la vez |
| **Severidad** | Media (alta probabilidad si no hay recordatorio; impacto total pero con aviso previo de la fecha) |
| **Mitigación actual** | ✅ Ciberseguridad **reabre el ticket de Jerure cada 3 meses** para renovar el certificado (confirmado por el usuario el 2026-10-26). La fecha también figura en `https://ciberseg.personal.com.py/certificados/oss.personal.com.py`. El riesgo restante es del lado del equipo: instalar a tiempo los archivos nuevos en los 3 gateways |
| **Acción requerida** | 1) Cuando se reabra el ticket (antes del **2027-01-20**), instalar el certificado nuevo en los 3 gateways con el mismo procedimiento del 2026-10-26 (precarga + 2 líneas de `LB.conf` + `configtest` + `reload`; ver la bitácora). 2) Evaluar un script que lo haga en los 3 a la vez |
| **Responsable** | Elías Alfonzo |

Detalle del certificado y plan de instalación: [`laboratorio/2026-10-26_certificado-lets-encrypt/`](../laboratorio/2026-10-26_certificado-lets-encrypt/).

---

## RIE-023 — Correo de los sistemas sin relay hacia destinatarios externos

| Campo | Detalle |
|---|---|
| **Descripción** | ✅ El correo de los sistemas del cluster sale por el módulo de email de NTF ([ADR-0010](adr/ADR-0010-envio-correo-sistemas-via-ntf.md)) hacia el Exchange interno `10.150.49.103:25`. Ese Exchange entrega a direcciones internas pero **no hace relay hacia dominios externos**. Además, los correos llegan a Outlook con el aviso "no se pudo comprobar la identidad del remitente" |
| **Causa** | El Exchange corporativo restringe el relay. El acceso al relay SMTP de Seguridad todavía no se pidió |
| **Impacto** | Los avisos a destinatarios externos (por ejemplo, contratistas desde Tembiapó) no llegan, y nadie se entera porque NTF no informa el fallo. Los internos llegan marcados como sospechosos, y un destinatario puede descartarlos ("si a una persona extraña le llega, no va a aceptar") |
| **Severidad** | Media (no bloquea el envío interno, pero impide el externo y erosiona la confianza en los avisos) |
| **Mitigación actual** | Remitente y alias con dirección completa ([TRB-020](07_Troubleshooting.md#trb-020--outlook-marca-los-correos-de-ntf-como-posible-phishing)). Solo usar NTF para destinatarios internos |
| **Acción requerida** | 1) Preguntar a Abel Díaz o Nico qué tema de ayuda de Jerure corresponde al relay SMTP de Seguridad; si no hay, cargar un ticket genérico, revisado antes por Norberto Núñez. 2) Informar la IP de origen (ver la verificación pendiente en [05_Configuracion.md](05_Configuracion.md#firewall-de-la-red-ovn_1-lxc-network-acl)). 3) Con la IP y el puerto del relay, ajustar la ruta y la ACL y probar con un destinatario interno y uno externo |
| **Responsable** | Elías Alfonzo (pedido) y Norberto Núñez (revisión y ajustes en NTF) |

---

## RIE-024 — Rutas agregadas a mano en los gateways (no persistentes)

| Campo | Detalle |
|---|---|
| **Descripción** | ✅ `FDO-GW-SRV` acumuló **10 rutas** agregadas con `ip route add` (7 destinos de monitoreo SNMP `10.12.151.x` y `10.147.5.119` vía `10.11.11.253`; `10.150.58.126` vía `192.168.0.1` en `eth0`; más la del NCE del 2026-11-12) que **no estaban en netplan**. Sobrevivían solo porque el contenedor llevaba 12 semanas sin reiniciar (desde el 2026-08-18). `PFR-GW-SRV` y `CAR-GW-SRV` verificados el 2026-11-12: sin rutas manuales |
| **Causa** | `ip route add` como solución rápida, sin su entrada en netplan. Agrava: `systemd-networkd` corre con el default `ManageForeignRoutes=yes`, así que cualquier `netplan apply` también borra esas rutas "ajenas" |
| **Impacto** | Tras un reboot o un `netplan apply`, el gateway pierde **en silencio** el monitoreo SNMP y la colecta hacia `10.147.x`. Nadie recibe un error: simplemente dejan de llegar datos |
| **Severidad** | Baja desde el 2026-11-12 (las rutas quedaron persistidas en `/etc/netplan/90-oss-rutas.yaml`; falta la prueba de reboot). Antes era Media |
| **Mitigación actual** | ✅ `90-oss-rutas.yaml` en `FDO-GW-SRV` con las 10 rutas, aplicado con `netplan try` y verificado (`proto static`). Ver [05_Configuracion.md](05_Configuracion.md#rutas-estáticas-persistentes-del-gateway-de-servicios-netplan) |
| **Acción requerida** | 1) Reboot controlado de `FDO-GW-SRV` en horario tranquilo y repetir la verificación (rutas + pings). 2) Confirmar dueño y uso de `10.12.151.30` (inalcanzable desde `.253`, sin rastro en ningún historial) y de `10.150.58.126`; retirarlas del YAML si nadie las reclama. 3) Rotar la community SNMP que quedó en claro en `/root/.bash_history` del contenedor y limpiar el historial. 4) Regla de equipo: ninguna ruta a mano sin netplan ([LL-021](12_Lecciones_Aprendidas.md#ll-021--una-ruta-agregada-con-ip-route-add-no-existe-hasta-que-está-en-netplan)) |
| **Recaída 2026-11-27** | 🔴 Aparecieron **10 rutas nuevas a mano** en `FDO-GW-SRV`, sin `proto static`: `10.12.151.226/.230/.242/.246` y `10.12.159.10/.38/.54/.58/.74/.86`. Todas menos `.54` coinciden con reglas nuevas de `ACL-OVN-1` para sitios Comap. Hay que sumarlas a `90-oss-rutas.yaml` y averiguar quién las agregó, para aplicar la regla de LL-021. Ver [`laboratorio/2026-11-27_alcance-oxigeno-huawei/`](../laboratorio/2026-11-27_alcance-oxigeno-huawei/README.md#hallazgo-lateral) |
| **Responsable** | Elías Alfonzo |

Detalle y bitácora: [`laboratorio/2026-11-12_ruteo-fdo-gw-srv-10147/`](../laboratorio/2026-11-12_ruteo-fdo-gw-srv-10147/).

---

## RIE-025 — Permisos VPN/SDP por IP con DNS round-robin

| Campo | Detalle |
|---|---|
| **Descripción** | ✅ `oss.personal.com.py` resuelve por round-robin a las 3 IP de los gateways, pero Seguridad otorga los accesos VPN/SDP por ip:puerto. Al 2026-11-26 solo está inventariado `10.143.11.8:443` (Franco) |
| **Causa** | El diseño de [ADR-0009](adr/ADR-0009-dns-fqdn-compartido-y-nombres-por-sitio.md) supone que el usuario puede llegar a cualquier sitio, y el modelo de permisos de la VPN se lo impide |
| **Impacto** | Un usuario con permiso a una sola IP falla en las conexiones que el DNS le manda a las otras dos. Además, el DNS no saca de la lista a un sitio caído |
| **Severidad** | Media |
| **Mitigación actual** | Ninguna. Los usuarios por VPN dependen de que su cliente reintente con otra IP. ✅ 2026-12-02: verificado que los 3 gateways responden igual (200, HSTS, 302 en el 80) |
| **Acción requerida** | VIP postergada el 2026-12-02 ([ADR-0011](adr/ADR-0011-vip-dedicada-oss-balanceador-sistemas.md#postergación-2026-12-02)). Por ahora: ticket genérico a Seguridad para sumar `192.168.91.117` y `10.11.11.12` (443 y 80) al servicio ADM-TECH-OSS del ticket #1083324: ticket #1101649, abierto el 2026-12-02. Queda abierto el riesgo de que un sitio caído siga recibiendo usuarios |
| **Responsable** | Elías Alfonzo + Rocío Duarte |

---

## Resumen de severidades

| Severidad | Riesgos |
|---|---|
| **Alta** | RIE-004 (CentOS 7 EOL) |
| **Media-Alta** | RIE-006 (sin backup) |
| **Media** | RIE-001c (mesh WireGuard manual), RIE-003 (proxy temporal), RIE-005 (sin VPN), RIE-011 (sesiones balanceador), RIE-012 (réplica BD entre sitios), RIE-014 (overcommit de memoria), RIE-018 (métricas de LXD sin autenticación), RIE-021 (`PFR-GW-SRV` sin snapshots), RIE-022 (certificado de 90 días sin renovación automática), RIE-023 (correo sin relay hacia destinatarios externos), RIE-025 (permisos VPN/SDP por IP con DNS round-robin) |
| **Baja** | RIE-009 (alta de servicio CAR1), RIE-010 (arranque lento Ubuntu 26.04), RIE-016 (acceso temporal del escáner de vulnerabilidades), RIE-017 (3 contenedores con límite de memoria ajustado), RIE-019 (certificados TLS no confiables y cifrados heredados), RIE-024 (rutas a mano en los gateways — persistidas en FDO el 2026-11-12, falta prueba de reboot) |
| **Resuelto** | RIE-001 (OVN entre PFR1 y CAR1), RIE-001b (WireGuard persistido en netplan), RIE-007 (IP de proxy confirmada), RIE-008 (IPs de operadores confirmadas), RIE-015 (carga SDI de VulnApp NG operativa el 2026-11-04), RIE-020 (gateways CAR/FDO homogeneizados el 2026-11-02) |
| **🟡 Posiblemente resuelto (pendiente confirmación formal)** | RIE-002 (3/3 nodos `ONLINE`, verificado en vivo 2026-10-06), RIE-013 (contenedor corriendo sobre `OVN_1` en Fernando, verificado en vivo 2026-10-06 — causa raíz original aún sin confirmar) |

---

## Documentos relacionados

| Tema | Documento |
|---|---|
| Plan de acción (próximos pasos) | [13_Linea_de_Tiempo.md](13_Linea_de_Tiempo.md) |
| Decisiones que generaron estos riesgos | [10_Decisiones.md](10_Decisiones.md) |
| Procedimientos de backup | [06_Operacion.md](06_Operacion.md) |
