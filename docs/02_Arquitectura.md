# 02 — Arquitectura del sistema

> **Audiencia:** Ingenieros de infraestructura, arquitectos, SRE.
> **Propósito:** Visión completa de la arquitectura: sitios, componentes, redes, almacenamiento y relaciones entre ellos.

---

## Visión general

El sistema es un **cluster LXD distribuido en 3 sitios geográficos**. Cada sitio tiene una o más VMs ejecutando LXD. Todos los nodos comparten una base de datos de cluster unificada, lo que permite gestionar contenedores desde cualquier nodo y migrarlos entre sitios.

```
         ┌─────────────────────────────────────────────────────┐
         │                   CLUSTER LXD                       │
         │                                                     │
         │   ┌───────────┐   ┌───────────┐   ┌───────────┐   │
         │   │  Sitio PFR │   │  Sitio CAR │   │  Sitio FDO │   │
         │   │  (Franco)  │   │(Carpinelli)│   │ (Fernando) │   │
         │   │            │   │            │   │            │   │
         │   │  ┌──────┐  │   │  ┌──────┐  │   │  ┌──────┐  │   │
         │   │  │ PFR1 │  │   │  │ CAR1 │  │   │  │ FDO1 │  │   │
         │   │  │ (VM) │  │   │  │ (VM) │  │   │  │ (VM) │  │   │
         │   │  │ DB   │  │   │  │ DB   │  │   │  │ 🔴   │  │   │
         │   │  │ líder│  │   │  │standby│  │   │  │pend. │  │   │
         │   │  └──────┘  │   │  └──────┘  │   │  └──────┘  │   │
         │   └───────────┘   └───────────┘   └───────────┘   │
         │         │                │                │         │
         │         └────────────────┴────────────────┘         │
         │        Red OVN (overlay) sobre WireGuard (underlay)  │
         │        ✅ Funcional PFR1↔CAR1 · 🔴 FDO1 pendiente    │
         └─────────────────────────────────────────────────────┘
```

> **Nota:** CAR1 fue instalado y unido al cluster en la segunda reunión (`reunion/segunda_reunion LXD _ Implementacion.vtt`). El cluster tiene 2 de los 3 miembros necesarios para quórum de alta disponibilidad de la base de datos (ver [Dqlite en 08_Glosario.md](08_Glosario.md#dqlite)). FDO1 (Fernando) sigue pendiente de instalación. La red OVN entre PFR1 y CAR1 es funcional gracias al transporte WireGuard — ver [ADR-0006](adr/ADR-0006-wireguard-underlay-ovn-multisitio.md).

---

## Sitios y nodos

| Sitio | Nombre largo | Prefijo nodos | Estado |
|---|---|---|---|
| PFR | Franco | PFR1, PFR2, ... | ✅ PFR1 instalado — miembro fundador, database-leader |
| CAR | Carpinelli | CAR1, CAR2, ... | ✅ CAR1 instalado y unido al cluster — database-standby |
| FDO | Fernando | FDO1, FDO2, ... | 🔴 Pendiente — sería el tercer miembro (completaría quórum de HA de base de datos) |

✅ Convención de nombres: `SITIO` + número secuencial (PFR1, CAR1, FDO1).

🟡 El equipo previó, a futuro, sumar sitios adicionales fuera de los tres iniciales (mencionados como candidatos: IT y Ciudad del Este). No hay compromiso de fecha ni de cantidad final — marcado como planificación abierta, no como alcance confirmado.

---

## Infraestructura subyacente

```
  Infraestructura física / hypervisor
  ┌──────────────────────────────────┐
  │         VMware (SBA/AIT)         │
  │                                  │
  │  ┌────────────────────────────┐  │
  │  │  VM Ubuntu (ej: PFR1)      │  │
  │  │                            │  │
  │  │  ┌─────────┐  ┌────────┐  │  │
  │  │  │  ns192  │  │nicsrv1 │  │  │
  │  │  │ Gestión │  │Servicio│  │  │
  │  │  │  /29    │  │(VLAN   │  │  │
  │  │  │         │  │ local) │  │  │
  │  │  └─────────┘  └────────┘  │  │
  │  │       │            │       │  │
  │  │       ▼            ▼       │  │
  │  │  ┌──────────────────────┐  │  │
  │  │  │       LXD 5.21       │  │  │
  │  │  └──────────────────────┘  │  │
  │  └────────────────────────────┘  │
  └──────────────────────────────────┘
```

- ✅ Las VMs corren Ubuntu Linux y son gestionadas por el equipo VMware (contacto: Cristian).
- ✅ Cada VM tiene **dos interfaces de red**, cada una con un propósito exclusivo (ver [ADR-0006](adr/ADR-0006-wireguard-underlay-ovn-multisitio.md#aclaración-importante-sobre-vlan-411-actualiza-adr-0002)):
  - **Interfaz de gestión** (`ns192` en Franco): exclusiva para SSH y administración del host y de LXD (Web UI, puertos 8443/8444). No se usa para tráfico de contenedores.
  - **Interfaz de servicio** (`nicsrv1`): exclusiva para el tráfico de contenedores (OVN). Vive en una VLAN local propia de cada sitio — **no necesita ser la misma VLAN en los tres sitios**.
- ✅ **Convención obligatoria:** el nombre de la interfaz de servicio debe ser idéntico en todos los miembros del cluster (`nicsrv1` en Franco y en Carpinelli), independientemente del nombre original que le haya asignado el sistema operativo (ej. `NS35`, `NS37`). Se logra renombrando la interfaz por MAC en `netplan`. Esto es un requisito de LXD para que un contenedor migrado de un nodo a otro pueda conservar su configuración de red. Ver [05_Configuracion.md](05_Configuracion.md).

---

## Redes del sistema

### Red de gestión (existente)

| Campo | Valor |
|---|---|
| Tipo | Subred IPv4 |
| Tamaño | /29 (6 IPs utilizables) |
| Uso | Acceso SSH a VMs, Web UI de LXD (puertos 8443/8444), proxy HTTP |
| Estado | ✅ Operativa |

### Red de contenedores — OVN sobre WireGuard

| Campo | Valor |
|---|---|
| Tecnología overlay (Capa 3) | OVN (Open Virtual Network) via MicroOVN |
| Tecnología de transporte inter-sitio (underlay) | WireGuard (mesh cifrada) — ver [ADR-0006](adr/ADR-0006-wireguard-underlay-ovn-multisitio.md) |
| Interfaz de servicio local | `nicsrv1` (mismo nombre en todos los nodos, VLAN local propia de cada sitio) |
| Uso | Comunicación entre contenedores, incluso entre sitios distintos |
| Estado | ✅ Funcional entre PFR1 y CAR1 · 🔴 Pendiente extender a FDO1 |

**Por qué el túnel nativo de OVN no fue suficiente:** el túnel de datos de OVN, viajando directamente sobre la red corporativa entre sitios en Capa 3 separada, es bloqueado por un elemento de red intermedio no identificado (confirmado en dos implementaciones independientes). WireGuard se agregó como capa de transporte underlay cifrada, sobre la cual corre el túnel de OVN. Ver el análisis completo en [ADR-0006](adr/ADR-0006-wireguard-underlay-ovn-multisitio.md).

```
  Capa 3 — Red virtualizada del cluster (OVN)     ← contenedores, tráfico este-oeste
  Capa 2 — Malla WireGuard cifrada (underlay)      ← túnel punto a punto entre sitios
  Capa 1 — Red de transporte corporativa (backbone) ← red IP existente entre sitios
```

> **Importante:** Mientras un sitio no tenga la malla WireGuard configurada hacia los demás, sus contenedores **no pueden comunicarse** con contenedores de otros sitios. Ver [11_Riesgos.md](11_Riesgos.md) y [10_Decisiones.md](10_Decisiones.md).

### Direccionamiento IP confirmado

✅ Confirmado (fuente original: [`onenote/Clúster-OSS/Planning/`](../onenote/Clúster-OSS/Planning/); re-verificado en vivo el 2026-10-10 contra el cluster real — ver nota debajo de la tabla).

**Red OVN_1 (`192.168.0.0/24`)** — red virtualizada este-oeste entre contenedores:

| Rango/IP | Asignación | Uso |
|---|---|---|
| `.1` – `.5` | Fija | Gateways de servicio por proyecto. ✅ Asignadas hoy: `.1` `PFR-GW-SRV`, `.2` `CAR-GW-SRV`, `.4` `FDO-GW-SRV`. Libres: `.3`, `.5` (reservadas para `CDE`, `IT` cuando se incorporen) |
| `.6` – `.10` | Fija | Gateways de operación y mantenimiento por sitio (proyecto `default`). ✅ Asignadas hoy: `.6` `PFR-GW-OAM`, `.8` `CAR-GW-OAM`, `.9` `FDO-GW-OAM`. Libres: `.7`, `.10` (reservadas para `CDE`, `IT`) |
| `.11` – `.99` | Fija | Contenedores de infraestructura con IP fija, asignados según necesidad — no reservado por rol fijo. ✅ Asignadas hoy (verificado en vivo 2026-10-24): `.11` `C-Colector-1`, `.12` `C-Loki-1`, `.13` `PFR-VULNAPP-DB`, `.14` `PFR-VULNAPP-APP`, **`.16` `CAR-SystemSMTP`** (servidor Postfix en `car.1`, no estaba documentado). 🟡 Reservadas para la migración de ADM-TECH: `.15` (DB), `.17` (APP), `.18`/`.19` (entorno de desarrollo). El resto (`.20`–`.99`) sigue libre |
| `.100` – `.253` | DHCP | Contenedores de aplicación (asignación dinámica vía OVN). Ej.: `.106` Kanboard, `.110`/`.111` `FDO-WS-1`/`PFR-WS-1` (NTF) |
| `.254` | Fija | Gateway de la red (`OVN_1.ipv4.address`) |

> 🟡 **Actualización 2026-10-10 (re-verificación en vivo):** esta tabla decía que `.11` era fija para "el primer contenedor balanceador (`PFR-LB`)" y que `.12`–`.99` estaba "sin asignar todavía". Eso describía un plan que no se sostuvo: `PFR-LB` se creó una sola vez, como demostración en una reunión (ver [13_Linea_de_Tiempo.md](13_Linea_de_Tiempo.md)), pero nunca quedó persistente — esa IP terminó reasignada a `C-Colector-1`. Verificado contra el cluster real (`lxc list --all-projects`) al dar de alta VulnApp NG: `.11` y `.12` ya estaban en uso (Colector y Loki) y `.13`/`.14` se asignaron recién ese día a VulnApp NG. 🔴 No está confirmado si existe algún criterio formal para asignar IPs dentro de `.11`–`.99` (por ejemplo, orden de creación) más allá de "la siguiente libre" — vale la pena preguntarlo antes de asumir un patrón. También se actualizó la fila `.1`–`.10`: Fernando (FDO) ya está incorporado con ambos gateways corriendo, por lo que ya no aplica como "reservado pendiente de incorporar" — solo quedan libres los lugares de `CDE` e `IT`.

**IPs y VLANs por host** (interfaz `nic_srv1`, red de servicio del proyecto `PRJ-OSS`):

| Sitio | Host | IP de gestión (`nic_oam`) | VLAN gestión | IP de servicio (`nic_srv1`) | VLAN servicio |
|---|---|---|---|---|---|
| Franco | `pfr-oss` | `10.143.11.228/29` | 410 | `10.143.11.8/26` | 411 |
| Carpinelli | `car-oss` | `192.168.91.116/27` | — | `192.168.91.117/27` | — |
| Fernando | `fdo-oss1` | `10.150.32.101/24` | 701 | `10.11.11.12/24` | 5 |

Esto confirma lo aclarado en [ADR-0006](adr/ADR-0006-wireguard-underlay-ovn-multisitio.md): la VLAN de servicio **no es la misma** entre sitios (411 en Franco, 5 en Fernando) — lo único que debe coincidir en todo el cluster es el **nombre lógico** de la interfaz (`nic_srv1`), no su VLAN física.

### IP que ve el firewall corporativo: entrada y salida

Los contenedores usan IP privadas de `OVN_1` (`192.168.0.x`) que la red corporativa no conoce. Por eso un permiso de firewall nunca lleva la IP de un contenedor: lleva la IP del punto por donde el tráfico entra o sale del cluster. Esa IP depende del **sentido** de la conexión.

| Sentido | Quién inicia la conexión | IP que ve el firewall | Franco | Carpinelli | Fernando |
|---|---|---|---|---|---|
| **Entrada** | Un usuario o sistema externo hacia una aplicación del cluster | IP de servicio del gateway de servicios (`*-GW-SRV`) | `10.143.11.8` | `192.168.91.117` | `10.11.11.12` |
| **Salida** | Una aplicación del cluster hacia un servicio corporativo (10.150.x: SDI, ciberseg, proxy, SMS) | IP de gestión del **host** del sitio | `10.143.11.228` | `192.168.91.116` 🟡 | `10.150.32.101` |
| **Salida desde el propio gateway** | El gateway de servicios (`*-GW-SRV`) hacia una red corporativa **fuera de `10.150.x`** por su interfaz de servicio `eth1` (NCE `10.147.x`, monitoreo SNMP `10.12.151.x`, DNS `10.129.4.x`) | IP de servicio del gateway (la misma de "Entrada") | `10.143.11.8` | `192.168.91.117` | `10.11.11.12` |

✅ Verificado en vivo el 2026-10-26 para Franco y Fernando (`ip route get 10.150.58.116`). 🟡 Carpinelli: es la IP de gestión con la que el nodo está registrado en el cluster y en el inventario de Jerure (`car-oss`), pero su ruta de salida no se probó.

✅ La fila "Salida desde el propio gateway" se verificó el 2026-11-12: `curl` desde `FDO-GW-SRV` al NCE conectó `from 10.11.11.12`. Ese tráfico no pasa por el host ni por el OAM: el gateway tiene IP propia en la LAN de servicio (IPVLAN) y sale directo por el router de esa LAN. Por eso el ticket #1089314 lista correctamente `10.11.11.12` y `10.143.11.8` como orígenes (🟡 pero `192.168.91.112` no corresponde a ningún contenedor de `PRJ-OSS`; el gateway de Carpinelli es `.117`).

> **Pendiente de definir:** 🟡 si la colecta hacia el NCE corre en un **contenedor de aplicación** (OVN `192.168.0.x`) y no en el gateway, su camino hacia `10.147.x` todavía no existe: las aplicaciones solo tienen ruta hacia `10.150.0.0/16` vía el OAM. Haría falta una ruta por el `*-GW-SRV` con NAT y la regla de ACL correspondiente. Ver [`laboratorio/2026-11-12_ruteo-fdo-gw-srv-10147/`](../laboratorio/2026-11-12_ruteo-fdo-gw-srv-10147/).

**Por qué la salida no usa la IP del gateway de OAM:** el tráfico de salida pasa por **dos NAT**.

```
 Contenedor 192.168.0.14
     │  ruta estática 10.150.0.0/16 via 192.168.0.6
     ▼
 PFR-GW-OAM   eth1 192.168.0.6 (OVN_1)
     │  NAT 1: masquerade de nftables en el contenedor
     ▼
 eth0 10.231.193.114 — red lxdbr_OAM (privada, solo existe dentro de cada host)
     │  NAT 2: lxdbr_OAM tiene ipv4.nat=true
     ▼
 Host pfr-oss, IP de gestión 10.143.11.228   ← IP visible para el firewall
     │
     ▼
 Red corporativa 10.150.x
```

`lxdbr_OAM` usa la misma subred (`10.231.193.0/24`) en los 3 hosts. Las IP `10.231.193.x` de los GW-OAM no son ruteables fuera del host y **no** deben usarse en permisos de firewall.

**Consecuencias:**

- Todos los contenedores de un sitio salen con la misma IP. Un destino permitido para las 3 IP de gestión queda alcanzable desde cualquier contenedor, presente o futuro. El control por contenedor lo hace la ACL `ACL-OVN-1`.
- Hoy los contenedores tienen la ruta hacia `10.150.0.0/16` fija a `192.168.0.6` (`PFR-GW-OAM`). Aunque un contenedor corra en otro sitio, sale por Franco. Para salir por Carpinelli o Fernando hay que cambiar esa ruta.
- Antes, un servidor tradicional (ej. `tec-calidad05`, `10.129.2.165`) usaba la misma IP para entrada y salida. En esta plataforma son distintas, y hay que usar la de la tabla según el sentido.

### Patrón de contenedor "gateway de servicios"

Cada sitio/proyecto tiene un contenedor dedicado que actúa como **router/gateway de entrada y salida de servicios** para ese sitio (ejemplo: `presidente-franco-ss-gw` en Franco). Este contenedor:

- Tiene **dos interfaces**: una hacia la red OVN interna (comunicación este-oeste entre contenedores del cluster) y otra ligada directamente a la interfaz física de servicio del host (`nicsrv1`), mediante el driver **IPVLAN** (ver [03_Componentes.md](03_Componentes.md)).
- Concentra la(s) IP(s) pública(s)/de servicio de ese sitio — por ejemplo, la IP histórica de un servicio que se está migrando se asigna a este contenedor, no a cada contenedor individual, evitando mezclar la IP de un proyecto con la de otro.
- Se configura como **router**: firewall habilitado, SSH deshabilitado (la administración se hace exclusivamente vía `lxc exec`, nunca por SSH directo, para reducir superficie de movimiento lateral), y límites de `journald` bajos (100 MB) porque no aloja aplicaciones ni genera logs significativos.

Ver la configuración completa del perfil en [05_Configuracion.md](05_Configuracion.md).

### Patrón de exposición de servicios: gateway + balanceador en dos etapas

A partir de esta reunión, la forma estándar de publicar un servicio web detrás del contenedor gateway de un sitio/proyecto es en **dos etapas**, reemplazando la redirección directa a nivel de host/VM que se había usado como prueba inicial. Ver la decisión completa, alternativas evaluadas y consecuencias en [ADR-0008](adr/ADR-0008-gateway-balanceador-dos-etapas.md).

```
   Petición externa (LAN corporativa)
            │
   ┌──────────────────────┐
   │  Contenedor GATEWAY   │  reglas de firewall (forwarder entrante + NAT saliente)
   │  (ver patrón arriba)  │  — misma función de siempre, ahora reenvía en 2 destinos
   └──────────────────────┘
            │
            ├── puerto 80/443 ──► ┌─────────────────────────┐
            │                     │  Contenedor BALANCEADOR │  Apache (proxy reverso)
            │                     │  IP fija (ej. .11)      │  TLS centralizado aquí
            │                     └─────────────────────────┘
            │                                  │
            │                     ruteo por URL/path (ej. /kanboard)
            │                                  ▼
            │                     Contenedor de SERVICIO (ej. Kanboard)
            │
            └── puerto dedicado (ej. 5432) ──► Contenedor de BASE DE DATOS
                                                (directo, sin pasar por el balanceador)
```

**Por qué dos etapas y no redirección directa:**

- El **balanceador** centraliza el certificado TLS de todos los servicios web de ese sitio en un solo lugar, en vez de instalarlo en cada contenedor de aplicación.
- Un mismo balanceador puede alojar múltiples servicios, enrutando por URL/path — no hace falta abrir un puerto nuevo en el gateway por cada aplicación web nueva.
- El **gateway** sigue concentrando exclusivamente el reenvío de tráfico y el NAT — no aloja aplicaciones ni lógica de ruteo por URL, manteniendo la separación de responsabilidades ya establecida.
- Servicios no-web (ej. una base de datos accedida directamente por su protocolo) pueden seguir recibiendo un puerto dedicado del gateway sin pasar por el balanceador — el modelo no obliga a todo el tráfico a ser HTTP.

> **Cuándo la redirección directa (sin balanceador) sigue siendo válida:** Norberto Núñez fue explícito en que el esquema anterior (firewall del host/VM redirigiendo directo a un contenedor) "es totalmente válido" y lo implementó varias veces — es más apropiado cuando hay **un solo servidor sin alta disponibilidad ni distribución por el cluster**. El modelo de dos etapas se adopta como estándar porque este cluster está pensado justamente para múltiples nodos y servicios distribuidos.

Ver la configuración del contenedor balanceador (perfil, firewall del gateway, Apache) en [05_Configuracion.md](05_Configuracion.md) y la ficha del componente en [03_Componentes.md](03_Componentes.md).

### Nombre de dominio compartido entre sitios (FQDN + DNS round-robin)

🟡 Diseño explicado por Norberto Núñez en `reunion/2026-10_llamada-abel-balanceadores-ntf-loki.vtt` (min. ~1:44-3:20 y ~21:50-23:50) — no implementado todavía (el DNS sigue sin pedirse, ver [ADR-0008 — Actualización HTTPS](adr/ADR-0008-gateway-balanceador-dos-etapas.md#actualización--https-para-kanboard-con-el-certificado-compartido-sin-pedir-uno-nuevo-2026-10-09)), pero ya es la intención de diseño acordada, no solo una idea suelta.

La idea es que los 3 balanceadores (uno por sitio) **compartan un mismo nombre de dominio** (FQDN), que el DNS resuelve a las 3 IPs de servicio (`10.143.11.8`, `192.168.91.117`, `10.11.11.12`) — en vez de que cada sitio tenga su propio nombre separado.

```
  usuario.com.py
       │
       ▼ consulta DNS
  oss.personal.com.py  ──► devuelve las 3 IPs, en un orden que rota en cada consulta:
                           10.143.11.8, 192.168.91.117, 10.11.11.12
       │
       ▼
  El navegador/aplicación del usuario elige una IP (normalmente la primera de la lista)
  y se conecta directo a ESE balanceador — no hay nada en el medio decidiendo por él.
```

**Puntos clave del diseño:**

- Es **DNS round-robin**, no un balanceador de carga centralizado: el servidor DNS simplemente **rota el orden** de las 3 IPs en cada respuesta — no sabe ni le importa cuál de los 3 sitios está más cargado o caído.
- Quien realmente elige a qué IP conectarse es **el cliente** (navegador o aplicación) — normalmente usa la primera IP de la lista que le devolvió el DNS, y si esa falla, el comportamiento de reintentar con la siguiente depende del cliente, no del DNS ni del cluster.
- No reemplaza al balanceador Apache de cada sitio — este mecanismo decide **a qué sitio** llega el usuario; el balanceador de ese sitio decide luego **a qué contenedor** dentro del sitio.
- Por eso, pedir el DNS implica dar de alta **las 3 IPs bajo el mismo nombre**, no un nombre por sitio — ver la solicitud pendiente en [ADR-0008](adr/ADR-0008-gateway-balanceador-dos-etapas.md).

> ✅ **Actualización 2026-10-16/21:** el nombre compartido tiene una excepción para clientes que solo alcanzan un sitio (ej. Comap → solo Fernando): un nombre propio por sitio, independiente del compartido. Ver [ADR-0009](adr/ADR-0009-dns-fqdn-compartido-y-nombres-por-sitio.md). El alta del nombre está en el ticket #1079305: hoy resuelve solo a `10.143.11.8`; las IP de Carpinelli y Fernando se suman después de la Etapa 2.

> ⏸️ **VIP postergada el 2026-12-02.** Se mantiene el round-robin y se piden los permisos VPN/SDP para las 3 IP. Motivo y condiciones para retomarla en [ADR-0011](adr/ADR-0011-vip-dedicada-oss-balanceador-sistemas.md#postergación-2026-12-02).
>
> *Propuesta original del 2026-11-26: reemplazar el round-robin por una VIP.* Los permisos de VPN/SDP se otorgan por ip:puerto, así que con round-robin un usuario con permiso a una sola IP falla cuando el DNS le devuelve otra (ver [RIE-025](11_Riesgos.md#rie-025--permisos-vpnsdp-por-ip-con-dns-round-robin)). Se acordó pedir una IP a Da Silva y configurarla como VIP dedicada para OSS en el balanceador de Sistemas, en TCP pasante para no romper el certificado de cliente de `/ntf`. El DNS apuntaría a la VIP. Decisión, alternativas y pendientes en [ADR-0011](adr/ADR-0011-vip-dedicada-oss-balanceador-sistemas.md).
>
> ```
>   Usuario ──VPN (1 permiso: VIP:443)──► VIP dedicada OSS (balanceador de Sistemas, TCP pasante)
>                                              │ health check + least connections
>                        ┌─────────────────────┼─────────────────────┐
>                        ▼                     ▼                     ▼
>                10.143.11.8:443      192.168.91.117:443      10.11.11.12:443
>                   (Franco)             (Carpinelli)           (Fernando)
> ```

> 🔴 **Requisitos previos antes de pedir el DNS (verificado 2026-10-16):**
> 1. ✅ **Los 3 gateways tienen que publicar lo mismo.** Resuelto con la Etapa 2 (2026-11-02) y re-verificado en vivo el 2026-11-26: los 3 publican lo mismo sin certificado de cliente. Ver [RIE-020](11_Riesgos.md#rie-020--gateways-de-car-y-fdo-no-homogéneos-con-pfr-bloquean-el-dns-compartido).
> 2. **Las redirecciones HTTP → HTTPS no pueden apuntar a IP fija.** Hoy PFR redirige a `https://10.143.11.8/`; con DNS debe ser `https://oss.personal.com.py/`.
> 3. **El certificado necesita SAN** con el FQDN. El actual de `AutoridadOSS` no tiene, y los navegadores modernos lo rechazan. Ver [RIE-019](11_Riesgos.md#rie-019--certificados-tls-no-confiables-y-configuración-tls-heredada-en-gateways-y-hosts).
> 4. **Cada gateway sirve a los usuarios de otros sitios.** CAR y FDO acceden por `OVN_1` a los contenedores de PFR (`192.168.0.106`, `192.168.0.14`); la ACL ya lo permite desde la Etapa 1.

### Modelo de multi-tenancy (proyectos LXD)

A partir de esta reunión, el equipo adoptó **proyectos LXD** (`lxc project`) como mecanismo de aislamiento entre equipos/áreas que comparten el cluster: cada proyecto tiene su propio conjunto de contenedores, perfiles, límites de recursos (CPU, memoria, redes, cantidad de instancias) y un grupo de identidad restringido a ese proyecto. Ver la decisión completa en [ADR-0007](adr/ADR-0007-proyectos-lxd-multitenancy.md) y la configuración en [05_Configuracion.md](05_Configuracion.md).

---

## Capa de almacenamiento

```
  ┌─────────────────────────────────┐
  │          LXD Storage Pool        │
  │                                  │
  │   Driver: ZFS                    │
  │   Disco: /dev/sda6               │
  │   Tamaño: 315 GB (en PFR1)       │
  │                                  │
  │   ┌──────────┐  ┌──────────┐    │
  │   │Contenedor│  │Contenedor│    │
  │   │  ubuntu1 │  │  ubuntu2 │    │
  │   └──────────┘  └──────────┘    │
  └─────────────────────────────────┘
```

- ✅ El almacenamiento es local a cada nodo. Cada nodo tiene su propio pool/volumen dedicado a LXD.
- 🟡 Los contenedores de un nodo usan el storage local de ese nodo.
- ✅ La migración de contenedores entre nodos transfiere los datos del storage origen al storage destino.
- 🟡 El particionamiento de disco puede variar levemente entre nodos según cómo se instaló cada VM: en PFR1 se usó un disco/partición dedicado (`/dev/sda6`, 315 GB) directamente para ZFS; en CAR1 el disco fue particionado con LVM, por lo que el volumen para LXD se creó como un nuevo volumen lógico (`lxd`) dentro del grupo de volúmenes existente, usando el espacio libre restante (ver [04_Instalacion.md](04_Instalacion.md)).

Ver decisión de ZFS en [10_Decisiones.md](10_Decisiones.md).

---

## Capa de acceso y autenticación

```
  Operador (navegador)
       │
       │ HTTPS:8443 / TLS
       ▼
  ┌──────────────────┐
  │   LXD Web UI     │
  │   (puerto 8443)  │
  │                  │
  │  Autenticación:  │
  │  Certificado TLS │
  │  + Token         │
  └──────────────────┘
       │
       ▼
  ┌──────────────────┐
  │   LXD daemon     │
  │   (lxd)          │
  │   puerto 8444    │
  └──────────────────┘
```

- ✅ Cada operador instala un certificado TLS en su navegador.
- ✅ El acceso a la Web UI es actualmente solo desde la red local (sin VPN).
- 🔴 Acceso VPN no configurado.

---

## Diagrama completo de componentes por nodo

```
  ┌──────────────────────────────────────────────────┐
  │                   VM (ej: PFR1)                   │
  │                                                   │
  │  ┌─────────────────────────────────────────────┐  │
  │  │                  LXD 5.21                   │  │
  │  │                                             │  │
  │  │  ┌───────────┐  ┌──────────┐  ┌─────────┐  │  │
  │  │  │  Storage  │  │ Network  │  │Contenedo│  │  │
  │  │  │ ZFS o LVM │  │   OVN    │  │  res    │  │  │
  │  │  │ (según    │  │          │  │         │  │  │
  │  │  │  nodo)    │  │          │  │         │  │  │
  │  │  └───────────┘  └──────────┘  └─────────┘  │  │
  │  └─────────────────────────────────────────────┘  │
  │                                                   │
  │  ┌──────────────┐  ┌────────────┐  ┌───────────┐  │
  │  │  MicroOVN    │  │  firewalld │  │ WireGuard │  │
  │  │  (snap)      │  │            │  │ (underlay)│  │
  │  └──────────────┘  └────────────┘  └───────────┘  │
  │                                                   │
  │  ┌──────────────────────────────────────────────┐  │
  │  │  Prometheus metrics endpoint (via LXD)        │  │
  │  └──────────────────────────────────────────────┘  │
  └──────────────────────────────────────────────────┘
```

---

## Flujo de despliegue de un nuevo contenedor

```
  1. Operador define perfil
     (cloud-init + dispositivos)
          │
          ▼
  2. Crea contenedor
     lxc launch ubuntu:24.04 nombre --profile perfil
          │
          ▼
  3. cloud-init ejecuta al primer boot
     (instala paquetes, configura servicios)
          │
          ▼
  4. Verifica estado
     cloud-init status → done
     ss -ntlp → puertos escuchando
          │
          ▼
  5. Opcional: crear imagen
     (para clonar este contenedor en el futuro)
```

---

## Documentos relacionados

| Tema | Documento |
|---|---|
| Descripción de cada componente | [03_Componentes.md](03_Componentes.md) |
| Procedimiento de instalación | [04_Instalacion.md](04_Instalacion.md) |
| Configuración de red y proxy | [05_Configuracion.md](05_Configuracion.md) |
| Decisión sobre OVN | [10_Decisiones.md](10_Decisiones.md) |
| Riesgos de red | [11_Riesgos.md](11_Riesgos.md) |
