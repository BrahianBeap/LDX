<?php
/**
 * consulta_audit.php  -  SOLO CLI, SOLO LECTURA
 *
 * Consulta celdas.auditlocalizador por rango de fechas, replicando la logica
 * de cgi y la agrupacion de reporting/dailyreport.php. Muestra el resultado
 * en una tabla de texto en la terminal.
 *
 * NO escribe en la base (solo SELECT). NO envia correo. NO se sirve por web:
 * si se accede por HTTP, corta de inmediato.
 *
 * Uso:
 *   php consulta_audit.php [desde] [hasta] [detalle] [numero] [user:NOMBRE]
 *     desde, hasta : YYYY-MM-DD   (por defecto: ayer y hoy)
 *     detalle      : la palabra "detalle" para incluir MSISDN (dato de abonado)
 *     resumen      : total de consultas por usuario (sin desglose por celda)
 *     numero       : un numero de linea; filtra por ese MSISDN. Se normaliza a
 *                    5959 + ultimos 8 digitos. Implica modo detalle.
 *     user:NOMBRE  : filtra por el usuario que hizo la consulta (p.ej. user:ayalaa)
 *   Los argumentos opcionales van en cualquier orden. Ejemplos:
 *     php consulta_audit.php 2026-12-01 2026-12-03 user:ayalaa
 *     php consulta_audit.php 2026-12-01 2026-12-03 detalle user:ayalaa
 *
 * OJO: esta tabla es el REGISTRO de consultas del localizador, no un padron de
 * lineas. Un numero aparece solo si fue localizado en el rango de fechas.
 *
 * Reusa la conexion de ws/config.vas.php. Si el script no esta en reporting/,
 * indicar la ruta con la variable de entorno OXI_VAS_CONFIG. Por defecto usa:
 *   /var/www/html/oxigeno/ws/config.vas.php
 */

// ---- Guard: nunca por web -------------------------------------------------
if (php_sapi_name() !== 'cli') {
    http_response_code(403);
    exit("Este script es solo para linea de comandos.\n");
}

// ---- Parametros y validacion ---------------------------------------------
$desde   = $argv[1] ?? date('Y-m-d', strtotime('-1 day'));
$hasta   = $argv[2] ?? date('Y-m-d');

$detalle = false;
$resumen = false;
$filtro  = null;                 // MSISDN normalizado a 5959+8
$fuser   = null;                 // usuario que hizo la consulta
foreach (array_slice($argv, 3) as $a) {
    if ($a === 'detalle') {
        $detalle = true;
    } elseif ($a === 'resumen') {
        $resumen = true;
    } elseif (preg_match('/^(?:user|usuario):(.+)$/i', $a, $m)) {
        $fuser = strtolower($m[1]);
        if (!preg_match('/^[a-z0-9_.\-]+$/', $fuser)) {
            fwrite(STDERR, "Usuario invalido: $fuser\n");
            exit(1);
        }
    } elseif (preg_match('/^\d{6,15}$/', $a)) {
        $filtro = '5959' . substr(preg_replace('/\D/', '', $a), -8);
    } else {
        fwrite(STDERR, "Argumento no reconocido: $a (use 'detalle', un numero o user:NOMBRE)\n");
        exit(1);
    }
}
if ($filtro !== null) $detalle = true;   // filtrar por numero implica mostrarlo

$re = '/^\d{4}-\d{2}-\d{2}$/';
if (!preg_match($re, $desde) || !preg_match($re, $hasta)) {
    fwrite(STDERR, "Fechas invalidas. Formato esperado: YYYY-MM-DD\n");
    exit(1);
}

// ---- Conexion (reusa config.vas.php, no copia credenciales) ---------------
$retorno = array('message' => array()); // config.vas.php escribe aca si falla
$cfg = getenv('OXI_VAS_CONFIG');
if ($cfg === false || $cfg === '') {
    $cfg = '/var/www/html/oxigeno/ws/config.vas.php';
}
if (!is_readable($cfg)) {
    fwrite(STDERR, "No se puede leer config.vas.php en: $cfg\n");
    fwrite(STDERR, "Indicar la ruta con: OXI_VAS_CONFIG=/ruta/ws/config.vas.php php consulta_audit.php ...\n");
    exit(1);
}
require($cfg);
if (!isset($pg_vas_link) || !$pg_vas_link) {
    fwrite(STDERR, "No se pudo conectar a la base vas.\n");
    exit(1);
}

// ---- Consulta (parametrizada, solo SELECT) --------------------------------
$cgi_case = "
    CASE
        WHEN split_part(cgi,'-',1) = '74405' THEN split_part(split_part(cgi,'-',3),' ',1)
        WHEN split_part(cgi,'-',1) = ''      THEN 'NO CGI'
        ELSE 'NO Personal-' || split_part(cgi,'-',1) || '-' || description
    END";

// filtros opcionales, con placeholders dinamicos ($3, $4, ...)
$params = array($desde . ' 00:00:00', $hasta . ' 23:59:59');
$conds  = array();
if ($filtro !== null) { $params[] = $filtro; $conds[] = 'msisdn = $' . count($params); }
if ($fuser  !== null) { $params[] = $fuser;  $conds[] = 'userinfo = $' . count($params); }
$extra = $conds ? ' AND ' . implode(' AND ', $conds) : '';

if ($resumen) {
    $sql = "
        SELECT T.usuario,
               COALESCE(u.name || ' ' || u.lastname, T.usuario) AS nombre,
               T.consultas, T.lineas, T.primera, T.ultima
        FROM (
            SELECT userinfo AS usuario, COUNT(*) AS consultas,
                   COUNT(DISTINCT msisdn) AS lineas,
                   MIN(DATE(insertdate)) AS primera,
                   MAX(DATE(insertdate)) AS ultima
            FROM celdas.auditlocalizador
            WHERE insertdate BETWEEN $1::timestamp AND $2::timestamp
              AND userinfo NOT IN ('KAKA')$extra
            GROUP BY userinfo
        ) AS T
        LEFT JOIN celdas.\"user\" u ON u.username = T.usuario
        ORDER BY T.consultas DESC";
    $cols = array('usuario', 'nombre', 'consultas', 'lineas', 'primera', 'ultima');
} elseif ($detalle) {
    $sql = "
        SELECT DATE(insertdate) AS fecha, userinfo AS usuario, msisdn,
               $cgi_case AS celda, COUNT(*) AS consultas
        FROM celdas.auditlocalizador
        WHERE insertdate BETWEEN $1::timestamp AND $2::timestamp
          AND userinfo NOT IN ('KAKA') AND msisdn <> ''$extra
        GROUP BY fecha, usuario, msisdn, celda
        ORDER BY fecha DESC, consultas DESC";
    $cols = array('fecha', 'usuario', 'msisdn', 'celda', 'consultas');
    fwrite(STDERR, "AVISO: modo detalle incluye MSISDN (dato de abonado). No lo saques del area.\n\n");
} else {
    $sql = "
        SELECT T.fecha, T.usuario,
               COALESCE(u.name || ' ' || u.lastname, T.usuario) AS nombre,
               STRING_AGG(DISTINCT
                   CASE WHEN T.celda LIKE 'NO%' THEN T.celda ELSE cell.name END, ', ') AS celdas,
               SUM(T.total) AS consultas
        FROM (
            SELECT DATE(insertdate) AS fecha, userinfo AS usuario,
                   $cgi_case AS celda, COUNT(*) AS total
            FROM celdas.auditlocalizador
            WHERE insertdate BETWEEN $1::timestamp AND $2::timestamp
              AND userinfo NOT IN ('KAKA')$extra
            GROUP BY fecha, usuario, celda
        ) AS T
        LEFT JOIN celdas.cell   ON cell.cellid::VARCHAR = T.celda::VARCHAR
        LEFT JOIN celdas.\"user\" u ON u.username = T.usuario
        GROUP BY T.fecha, T.usuario, nombre
        ORDER BY T.fecha DESC, consultas DESC";
    $cols = array('fecha', 'usuario', 'nombre', 'celdas', 'consultas');
}

$res = pg_query_params($pg_vas_link, $sql, $params);
if ($res === false) {
    fwrite(STDERR, "Error en la consulta: " . pg_last_error($pg_vas_link) . "\n");
    pg_close($pg_vas_link);
    exit(1);
}

$rows = pg_fetch_all($res) ?: array();
pg_free_result($res);
pg_close($pg_vas_link);

// ---- Impresion en tabla de texto -----------------------------------------
function recortar($s, $max) {
    $s = (string)$s;
    return (mb_strlen($s) > $max) ? mb_substr($s, 0, $max - 1) . '…' : $s;
}

$MAXCOL = 48; // ancho maximo de una columna
$w = array();
foreach ($cols as $c) $w[$c] = mb_strlen($c);
foreach ($rows as $r) {
    foreach ($cols as $c) {
        $w[$c] = max($w[$c], mb_strlen(recortar($r[$c], $MAXCOL)));
    }
}
$linea = function ($celdas) use ($cols, $w) {
    $out = array();
    foreach ($cols as $c) {
        $v = recortar($celdas[$c] ?? '', $w[$c]);
        $out[] = $v . str_repeat(' ', $w[$c] - mb_strlen($v));
    }
    return '| ' . implode(' | ', $out) . ' |';
};

echo "\nauditlocalizador  |  desde $desde 00:00:00  hasta $hasta 23:59:59";
echo "  |  modo: " . ($resumen ? "resumen por usuario" : ($detalle ? "DETALLE (con MSISDN)" : "agregado por celda"));
if ($filtro !== null) echo "  |  msisdn = $filtro";
if ($fuser  !== null) echo "  |  usuario = $fuser";
echo "\n";

$sep = '+';
foreach ($cols as $c) $sep .= str_repeat('-', $w[$c] + 2) . '+';
echo $sep . "\n";
echo $linea(array_combine($cols, $cols)) . "\n";
echo $sep . "\n";
foreach ($rows as $r) echo $linea($r) . "\n";
echo $sep . "\n";
echo "Total de filas: " . count($rows) . "\n";
