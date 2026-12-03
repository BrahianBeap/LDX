# Oxígeno original: manual de usuario

> **Fecha:** 2026-12-03 · Volver al [índice](README.md)
> Indicadores: ✅ visto en el código · 🟡 inferencia razonable · 🔴 pendiente de validación funcional.

Este manual está organizado **por tareas**. Los nombres de menús, botones y campos son los que aparecen en el HTML del portal. No se abrió el portal con un usuario real: el aspecto de cada pantalla queda 🔴 pendiente de validación funcional.

Todos los números de línea y datos de los ejemplos son **ficticios**.

---

## 1. Ingresar al portal

| | |
|---|---|
| **Quién** | Cualquier persona con usuario del dominio (LDAP) o con usuario local de Oxígeno |
| **Dónde** | `http://oxigeno.personal.com.py:2020/login`. La raíz del puerto 80 también redirige ahí |

**Pasos:**

1. Escribir el usuario y la clave.
2. Elegir si es un usuario del dominio o uno local. 🔴 Cómo se ve esta opción en la pantalla.
3. Marcar "recordar" para mantener la sesión 30 días. Sin marcarla, dura 1 día.

**Qué pasa después:**

- Si el usuario tiene **Localizador**, entra directo a esa pantalla. Si no, entra al **Calendario de TP** (`login.php:13-16`).
- La primera vez que entra un usuario del dominio, Oxígeno lo crea solo y avisa por correo al administrador. 🔴 Qué permisos recibe de entrada.

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| Usuario o Password TPPY incorrecto. | El dominio rechazó la clave | Revisar la clave del dominio |
| El servidor LDAP no responde. | Oxígeno no llega al directorio | Avisar a soporte |
| El usuario está bloqueado para ingresar. | El usuario está desactivado | Pedir la activación a un administrador |
| Usuario o Password incorrecto. | Usuario local con clave errónea | Usar "olvidé mi clave" |

**Recuperar la clave** (usuarios locales): la pantalla de ingreso permite pedir una clave nueva por **SMS** o por **correo** (`ws/user/reset.php`).

**Pedir un usuario:** el formulario de registro crea la solicitud **bloqueada** hasta que un administrador la active (`ws/user/register.php`).

### Menú según permisos

| Menú | Opción | Aparece si el usuario tiene |
|---|---|---|
| Estadísticas | Charging Gateway, DPI Histórico, SiteSee, Core Network | Sitios y Celdas (Listar/Exportar) |
| Tareas | Calendario de TP | Siempre |
| Tareas | Subscribers MSOFTX | Subscribers MSOFTX |
| Herramientas | Sitio Fuera de Servicio | Sitios y Celdas (Listar/Exportar) |
| Herramientas | Tráfico PS 0-30 | Traffic 0-30 DWH |
| Herramientas | SMSC | SMSC |
| Herramientas | Localizador y acceso directo a LaRed | Localizador |
| Gestiones | Sitio, Celda, Proyecto | Sitios y Celdas (Listar/Exportar) |
| Configuraciones | Usuario | Perfil administrador (nivel 1) |

✅ Un usuario con perfil de nivel 3 ("otras gerencias") solo ve el calendario: cualquier otra pantalla lo devuelve ahí.

---

## 2. Localizar una línea

| | |
|---|---|
| **Quién** | Usuarios con el acceso **Localizador** y perfil 1 o 2 |
| **Dónde** | **Herramientas → Localizador** |
| **Uso** | Es la función más usada del portal: 1316 consultas en el último mes |

**Pasos:**

1. En el buscador "¿Qué línea querés localizar?", escribir la línea con 9 a 12 dígitos. Por ejemplo, `09XXXXXXXX` o `5959XXXXXXXX`.
2. Presionar **Enter**.
3. Esperar el resultado. El portal consulta la red en vivo y puede tardar varios segundos.

Se pueden buscar **varias líneas a la vez** separándolas con `|`. Por ejemplo: `09XXXXXXX1|09XXXXXXX2`.

```mermaid
flowchart TD
    A["Escribir la línea y Enter"] --> B{"¿9 a 12 dígitos?"}
    B -- "No" --> B1["Aviso: Ingresá por lo menos 9 dígitos"]
    B -- "Sí" --> C{"¿Sesión vigente y acceso Localizador?"}
    C -- "No" --> C1["Tu sesión expiró / No tenés permiso"]
    C -- "Sí" --> D{"¿Tiene sesión de datos 4G?"}
    D -- "Sí" --> E["Ubicación desde el gateway de datos"]
    D -- "No" --> F["Ubicación forzada desde la central"]
    E & F --> G{"¿Dónde está registrada?"}
    G -- "Paraguay (744)" --> H["Marcador en el sitio y la celda + ficha"]
    G -- "Otro país" --> I["Ficha con país y operadora + aviso de roaming"]
    G -- "En ningún lado" --> J["Aviso: no se encuentra registrada en la red"]
    G -- "IMSI vacío" --> K["Aviso: no pertenece a Personal PY / portada"]
```

**Cómo leer el diagrama.** Cada rombo es una decisión que toma el código (`js/app/personal.lbs.js:173-220` y `ws/lbs/getProfile.php`). Los rectángulos finales son lo que ve el usuario.

**Qué se recibe:**

| Bloque de la ficha | Campos |
|---|---|
| Servicio | ESTADO (ON/OFF), TIEMPO, UPDATE LOCATION, PLAN, LTE, APN, PCRF, CUOTA PCRF y DATOS MÓVILES (sesión de datos) |
| Localización | DEPARTAMENTO, DISTRITO, LOCALIDAD, SITIO, CELDA, TECNOLOGÍA, CGI, VLR, UGW y THROUGHPUT. En roaming: RED, PAÍS y ZONA |
| Dispositivo | CHIP, IMSI, ICCID, IMEI (con la marca "en Blacklist" si corresponde) y EQUIPO |
| Restricciones | Resumen de bloqueos de la línea |

**Cómo interpretar los resultados:**

| Lo que se ve | Qué significa |
|---|---|
| Marcador en el mapa con la ficha completa | La línea está en la red de Personal. La ubicación es la **celda** (antena), no un punto exacto |
| "INFO! … roaming" en verde | La línea está en el exterior. Se muestra el país, no la celda |
| "La línea … no se encuentra registrada en la red." | La línea está apagada, sin señal o sin registro reciente |
| "La línea … no pertenece a Personal PY." | El número no es de Personal |
| "ESTADO ACTUAL DE …: … EN: \<operadora\>" | La línea se portó a otra operadora |
| "Error de red TCP/IP." | Falló la consulta a la central. Reintentar más tarde |
| Ficha sin TECNOLOGÍA ni SITIO | La celda no está en el inventario del portal |

> **Nota:** cada consulta queda registrada con el usuario que la hizo y llega al **reporte diario del localizador**.

### Otras herramientas del mapa

Están en la barra de la pantalla del localizador:

| Botón | Qué hace | Requiere |
|---|---|---|
| **Tracking** | Recorrido de una línea entre dos fechas. "Buscar por": Packet-Switched, Circuit-Switched o Timing Advance | Tracking PS. ✅ Timing Advance devuelve "Parámetro incorrecto." |
| **IMEI last event** | Último equipo usado por una línea, o última línea usada por un equipo. "Buscar por": MSISDN o IMEI | IMEI History |
| **Penitenciarías** | Marca en el mapa las penitenciarías cargadas | — |
| **Sitios por BSC / por RNC / Sitios LTE** | Pinta en el mapa los sitios de una controladora o banda | — |
| **Abrir La Red** | Abre la misma consulta en svatool (`lared/lbs.php`) en otra pestaña | — |
| **Buscar un lugar…** | Centra el mapa en una dirección | — |

✅ Cada minuto, el mapa vuelve a marcar los sitios fuera de servicio.

---

## 3. Consultar una línea desde LaRed (svatool)

✅ LaRed no tiene pantalla en este servidor. **svatool** pide a Oxígeno la ficha ya armada en HTML (`lared/getue.php`) y la muestra. Oxígeno no pide usuario ni registra quién consultó.

🔴 El aspecto de la pantalla en svatool, quién tiene acceso y si svatool registra al usuario deben confirmarse en ese sistema.

**Qué se recibe:** pestañas de servicio, ubicación (con la indicación de si el distrito tiene cobertura 4G), **restricciones en circuito** (por falta de saldo, por deactive, por mora, llamadas entrantes y salientes y roaming) y equipo (con datos OTA).

---

## 4. Administrar sitios, celdas y proyectos

| | |
|---|---|
| **Quién** | Listar y exportar: **Sitios y Celdas (Listar/Exportar)**. Editar: **Sitios (Editar)** o **Celdas (Editar)** |
| **Dónde** | **Gestiones → Sitio**, **Gestiones → Celda** y **Gestiones → Proyecto** |

### Dar de alta un sitio

1. En **Gestiones → Sitio**, abrir el formulario de alta.
2. Completar: Sitio ID, Nombre, Dirección (opcional), Latitud, Longitud, Proyecto, ¿Es compartido? (y la Operadora), Tipo de Estructura, Altura Estructura, Tipo de Montaje, Altura Antena RF, Área Cobertura, Propósito, Tecnología Final, Fecha Auditoría QC (opcional) y Notas/Observaciones.
3. Guardar. 🟡 El portal completa la dirección y la elevación a partir de las coordenadas, con servicios externos.

### Dar de alta una celda

1. En **Gestiones → Celda**, abrir el formulario de alta.
2. Completar: Sitio, Tecnología (`[G] 2G`, `[U] 3G`, `[L] 4G`), Banda, Primer Cell-ID, LAC, Sector/es, Controladora, Solución, Latitud y Longitud de la RRU, Azimuth (separado por coma, por ejemplo `20,140,260`), ¿Registrar Tilt?, Tilt Mecánico y Tilt Eléctrico (por ejemplo `0,0,0` y `7,7,7`), Tipo Antena (opcional) y Observaciones.
3. Guardar.

> **Advertencia:** el chequeo automático de celdas corre 4 veces por día y actualiza sitios y celdas según lo que reporta la red. 🟡 Un dato cargado a mano que no coincida con la red puede ser modificado por ese proceso.

### Exportar y descargar planillas RF

- Desde Sitio y Celda se exporta a Excel. El archivo se genera con el nombre `Sitios_y_Celdas_<usuario>_<fecha>.xlsx`.
- Desde Celda se descargan las **planillas RF** de GSM, UMTS y LTE. Se regeneran **todos los días a las 02:00**: lo que se descarga es la foto de esa madrugada.

### Cargar proyectos

**Gestiones → Proyecto** permite crear, modificar y **subir una planilla** (xls o csv) con proyectos. Requiere **Sitios (Editar)**.

---

## 5. Agendar un trabajo programado

| | |
|---|---|
| **Quién** | Cualquier usuario con sesión |
| **Dónde** | **Tareas → Calendario de TP** |

**Pasos:**

1. Hacer clic en el día, o usar el botón para agregar un evento.
2. Completar: Etiquetar con, Título, Inicio, Fin, Modalidad (Trabajo en sitio, Trabajo remoto o Trabajo en la vía pública), Descripción, Servicio Afectado, Impacto y Responsable.
3. En **Enviar/Notificar**, elegir las áreas: Dirección Tecnología, CSR PY, CORE y SVA, Calidad Técnica, Analistas A&T, Ingeniería PY e Infraestructura PY.
4. Elegir la **Alerta agenda del Outlook**: sin recordatorio o de 15 minutos a 12 horas antes.
5. **Add Event**.

```mermaid
flowchart LR
    A["Add Event"] --> B["Se guarda en el calendario de Oxígeno"]
    B --> C["Mensaje: Se agregó el Evento N - TÍTULO"]
    B --> D["Invitación de Outlook (.ics) a las áreas elegidas"]
    B --> E["Registro en SIGAT"]
```

**Qué se recibe:** el mensaje "Se agregó el Evento \<número\> - \<TÍTULO\>" y, en el Outlook de las áreas notificadas, una invitación con el recordatorio elegido. Al modificar el evento llega una actualización; al cancelarlo, una cancelación.

🔴 Confirmar con las áreas que la invitación llega y que el evento aparece en SIGAT.

---

## 6. Ver estadísticas

| Opción del menú | Qué muestra | Cómo se usa |
|---|---|---|
| **Charging Gateway** | Tráfico de datos por operadora, país, departamento, distrito, sitio, celda, APN, servicio y código de resultado | Elegir filtros y rango de tiempo. Las combinaciones se pueden guardar como plantilla |
| **DPI Histórico** | Tráfico por servicio, usuarios activos (MAU) y usuarios pesados | Elegir el gráfico. Los administradores cargan la lista MAU |
| **SiteSee** | Estado y estadísticas del parque de sitios | La pantalla se recarga sola cada hora |
| **Core Network** | Uso de licencias de los equipos del núcleo (USN, UGW, CGW, DGW y HSS) | Elegir equipo, ítem y granularidad. Se actualiza cada hora |

🔴 Charging Gateway, DPI Histórico y SiteSee no tuvieron consultas en el último mes: validar si siguen vigentes.

---

## 7. Otras tareas del menú

### Ver sitios fuera de servicio

**Herramientas → Sitio Fuera de Servicio.** Muestra cuántos sitios están caídos por hora y su impacto. El contador del encabezado se actualiza cada minuto. Los datos se renuevan **cada 10 minutos**.

### Consultar el SMSC

**Herramientas → SMSC** (acceso **SMSC**). Lista los mensajes registrados por el SMSC para una línea. Los datos llegan casi en tiempo real, salvo durante la reconexión diaria de las 15:00 y las 21:00 (unos 5 minutos).

### Tráfico PS 0-30

**Herramientas → Tráfico PS 0-30** (acceso **Traffic 0-30 DWH**). Permite subir una planilla de líneas y obtener su tráfico y equipo. 🔴 Sin uso en el último mes.

### Subscribers MSOFTX

**Tareas → Subscribers MSOFTX** (acceso **Subscribers MSOFTX**). Pide a las centrales de voz la exportación completa de abonados del VLR y deja los archivos para descargar. 🔴 Sin uso registrado en el último mes; los últimos archivos son de julio de 2026.

### Administrar usuarios

**Configuraciones → Usuario** (solo perfil administrador). Permite buscar, editar, bloquear y borrar usuarios. En **Accesos Especiales** se marcan: Localizador, Tracking PS, Traffic 0-30 DWH, IMEI History, SMSC, Sitios y Celdas (Listar/Exportar), Sitios (Editar), Celdas (Editar), Subscribers MSOFTX y Otros.

- Al elegir el perfil de nivel 2, se activa **Localizador** automáticamente.
- Al elegir el perfil de nivel 3, se quitan todos los accesos especiales.
- 🔴 Los nombres de los perfiles se cargan desde la base y no se vieron.

### Cambiar la clave o el tema

En el menú del usuario (arriba a la derecha): **Cambiar Contraseña** y **Salir**. El color del tema se guarda por usuario.

---

## 8. Resultados automáticos

Estas salidas no las pide nadie: se generan solas.

| Salida | Cuándo | Cómo se recibe | Quién la recibe |
|---|---|---|---|
| **Localizador - Reporte Diario** | Todos los días a las 09:00 | Correo con el resumen de consultas del día anterior por usuario | ✅ 2 direcciones fijas en el código. 🔴 Confirmar que siguen vigentes |
| **SMSC - Oxigeno** | Todos los días después de las 02:00 | Correo con el resultado de la consolidación del SMSC | ✅ 1 dirección fija |
| Planillas RF (GSM, UMTS y LTE) | Todos los días a las 02:00 | Descarga desde **Gestiones → Celda** | Usuarios con acceso al inventario |
| Inventario de sitios y celdas | 03:03, 12:03, 18:03 y 21:03 | Se ve actualizado en Sitio, Celda y el mapa | Todos |
| Sitios fuera de servicio | Cada 10 minutos | Contador del encabezado y pantalla de fuera de servicio | Todos |
| Uso de licencias del núcleo | Cada hora | **Core Network** | Usuarios de Estadísticas |
| Avisos de fallas de los procesos | Cuando un colector o chequeo falla | Correo y, en los chequeos de celdas, SMS | 🔴 Destinatarios no confirmados |
| Reporte de voicemail | Todos los días a las 09:00 | ✅ **No llega a nadie**: el correo no tiene destinatarios activos | — |
| Reportes de SiteSee (celdas, KPI de celdas y DPI mensual) | 09:00, 03:00 y el día 3 a las 07:00 | Los genera **otro servidor** (`10.150.12.173`). Oxígeno solo los dispara | 🔴 Consultar al dueño de SiteSee |
