# Bot RPA · Registro de Ingresos PeopleSync

Bot de automatización (RPA) en **Python + Selenium** que lee un dataset de
empleados desde un archivo Excel y registra cada alta en el formulario web
**PeopleSync HRIS** (`https://the-paul2002.github.io/Proyecto-IA-/Homework1/`),
verificando cada registro antes de continuar con el siguiente, todo dentro de
la misma sesión de navegador.

## Índice

- [Descripción](#descripción)
- [Hallazgos importantes sobre el formulario](#hallazgos-importantes-sobre-el-formulario)
- [Requisitos previos](#requisitos-previos)
- [Instalación](#instalación)
- [Configuración](#configuración)
- [Cómo ejecutar](#cómo-ejecutar)
- [Programar en Windows Task Scheduler](#programar-en-windows-task-scheduler)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Logging y evidencias](#logging-y-evidencias)
- [Manejo de errores y modo resume](#manejo-de-errores-y-modo-resume)
- [Troubleshooting](#troubleshooting)

## Descripción

El bot automatiza el alta de hasta 50 colaboradores:

1. Lee el Excel `Ingreso_Personal_Agosto.xlsx` (ruta configurable) con pandas.
2. Normaliza los datos (fechas a `AAAA-MM-DD`, DNI/teléfono a texto, etc.).
3. Abre Chrome una sola vez y navega al formulario.
4. Por cada empleado: completa todos los campos obligatorios, hace click en
   **"Registrar Ingreso"** y verifica de forma robusta (con `WebDriverWait`)
   que el contador **"Ingresos registrados hoy: X de 50"** incrementó y que
   apareció una fila nueva en la tabla con el DNI correspondiente.
5. El formulario se limpia solo tras cada alta exitosa (comportamiento nativo
   de la página) — el bot **nunca recarga la página** entre registros.
6. Si un registro falla, se captura una screenshot, se loguea el error, se
   limpia el formulario manualmente y se continúa con el siguiente sin
   detener el lote.
7. Al final se imprime un resumen: exitosos / omitidos / fallidos, con
   detalle de DNIs y motivos.

## Hallazgos importantes sobre el formulario

Antes de programar se inspeccionó el DOM real del formulario (no se
adivinaron selectores). Dos hallazgos relevantes que cambian el enfoque
respecto a la descripción inicial de la tarea:

**1. No es un wizard multi-paso.** El indicador visual de "Paso 1 / Paso 2 /
Paso 3" es puramente decorativo. En el HTML real, **las secciones "Datos
Personales" y "Datos Laborales" están visibles simultáneamente** en una sola
página, y hay un único botón **"Registrar Ingreso"** que valida y envía todos
los campos a la vez. No existen botones "Siguiente"/"Next" que naveguen entre
pasos. El bot llena todos los campos y hace un solo submit.

**2. El formulario es 100% client-side.** No hay backend ni llamadas de red:
al hacer click en "Registrar Ingreso", JavaScript valida los campos,
incrementa un contador en memoria, agrega una fila a una tabla en el DOM y
limpia el formulario. Por eso el "reinicio" entre registros ocurre solo
(`limpiarFormulario()`), sin recargar la página.

**3. Incompatibilidad de datos en "Género".** El `<select id="genero">` del
formulario solo ofrece **"Masculino"** y **"Femenino"**. El dataset de 50
empleados incluye también los valores **"No binario"** y **"Prefiero no
indicar"** (26 de 50 registros, 52%). Como el formulario no tiene una opción
válida para representarlos, el bot **omite estos registros por defecto** y
los reporta explícitamente en el log y en el resumen final como "omitido por
género no soportado", en lugar de forzar un valor incorrecto. Este
comportamiento es configurable (ver [Configuración](#configuración)).

Con la configuración por defecto (`skip`), el resultado esperado de una
corrida completa es **24/50 exitosos, 26 omitidos por género**, 0 fallidos.

Selectores verificados usados por el bot (ver `src/form_page.py`):

| Campo | Selector | Tipo |
|---|---|---|
| Apellidos y Nombres | `#nombres` | input text |
| N° Documento (DNI) | `#dni` | input text (8 dígitos) |
| Fecha de Nacimiento | `#fecha_nacimiento` | input date |
| Género | `#genero` | select (solo Masculino/Femenino) |
| Teléfono | `#telefono` | input tel (9 dígitos, inicia en 9) |
| Correo Electrónico | `#correo` | input email |
| Área / Departamento | `#area` | select |
| Puesto / Cargo | `#puesto` | select con optgroups |
| Tipo de Contrato | `#contrato` | select |
| Sede / Oficina | `#sede` | select con optgroups |
| Fecha de Ingreso | `#fecha_ingreso` | input date |
| Modalidad de Trabajo | `input[name="modalidad"]` | radio-pill (click en el `<label>`) |
| Botón enviar | `#btn-registrar` | button |
| Botón limpiar | `button[onclick*="limpiarFormulario"]` | button |
| Contador | `#counter` | span |
| Tabla de registros | `#tabla-body` | tbody |

## Requisitos previos

- **Python 3.10+** (probado con Python 3.11.9)
- **Google Chrome** instalado (probado con Chrome **151.x**; el bot resuelve
  automáticamente la versión de chromedriver compatible, ver
  [driver_factory.py](src/driver_factory.py))
- Windows 10/11 (el `run.bat` y las instrucciones de Task Scheduler están
  pensadas para Windows; el código Python en sí es multiplataforma)
- Acceso a internet la primera vez que se ejecuta (para que `webdriver-manager`
  descargue el chromedriver correspondiente; luego queda cacheado localmente)

## Instalación

```powershell
# 1. Clonar o copiar el repositorio y ubicarse en la carpeta del proyecto
cd ruta\al\proyecto

# 2. Crear un entorno virtual
python -m venv venv

# 3. Activar el entorno virtual
venv\Scripts\activate

# 4. Instalar dependencias
pip install -r requirements.txt

# 5. Crear el archivo de configuración local a partir del ejemplo
copy .env.example .env
```

> **Nota sobre el dataset:** el archivo Excel con los datos de los empleados
> (`Ingreso_Personal_Agosto.xlsx`) **no se incluye en el repositorio** porque
> contiene datos personales (DNI, teléfono, correo, fecha de nacimiento).
> Colócalo manualmente en la raíz del proyecto (o en cualquier ruta local) y
> apunta `EXCEL_PATH` en tu `.env` hacia esa ubicación antes de ejecutar el
> bot. El `.gitignore` ya excluye cualquier `*.xlsx` para evitar subirlo por
> accidente.

## Configuración

Toda la configuración vive en `.env` (ver [`.env.example`](.env.example) con
cada variable documentada) y puede sobreescribirse por línea de comandos.
**Nada está hardcodeado en el código**: URL, ruta del Excel, timeouts, modo
headless, carpetas de logs/screenshots, etc. se leen de config.

Variables principales:

| Variable | Descripción | Default |
|---|---|---|
| `FORM_URL` | URL del formulario | (obligatoria) |
| `EXCEL_PATH` | Ruta al Excel con el dataset | (obligatoria) |
| `EXCEL_SHEET_NAME` | Hoja a leer (vacío = primera) | vacío |
| `HEADLESS` | Chrome sin ventana visible | `false` |
| `EXPLICIT_WAIT_SECONDS` | Timeout de `WebDriverWait` | `15` |
| `IMPLICIT_WAIT_SECONDS` | Espera implícita del driver | `2` |
| `CHROMEDRIVER_PATH` | Ruta manual a chromedriver (fallback) | vacío (auto) |
| `LOG_DIR` / `SCREENSHOT_DIR` | Carpetas de salida | `./logs`, `./screenshots` |
| `LOG_LEVEL` | Nivel de logging | `INFO` |
| `STATE_FILE` | Archivo JSON para el modo resume | `./state/registrados.json` |
| `RESUME` | Saltar DNIs ya registrados en corridas previas | `true` |
| `MAX_RECORDS` | Límite de registros a procesar (pruebas) | vacío (todos) |
| `GENERO_UNSUPPORTED_ACTION` | `skip` / `default` / `alternate` | `skip` |
| `GENERO_DEFAULT_VALUE` | Valor forzado si `GENERO_UNSUPPORTED_ACTION=default` | `Masculino` |

Todas estas variables también aceptan override por CLI (`--url`, `--excel`,
`--headless`/`--no-headless`, `--limit`, `--resume`/`--no-resume`,
`--genero-unsupported-action`, etc.). Ejecuta `python run_bot.py --help` para
ver la lista completa.

## Cómo ejecutar

```powershell
# Activar el entorno virtual si no está activo
venv\Scripts\activate

# Prueba rápida con 1 solo registro, navegador visible
python run_bot.py --limit 1 --no-headless

# Prueba con 5 registros
python run_bot.py --limit 5

# Lote completo (50 registros), headless (recomendado para Task Scheduler)
python run_bot.py --headless

# Reprocesar todo ignorando el estado de corridas previas
python run_bot.py --headless --no-resume
```

También puedes usar `run.bat` (reenvía los argumentos):

```powershell
run.bat --headless
```

Al finalizar, el bot imprime (en consola y en `logs/`) un resumen como:

```
RESUMEN FINAL
Total procesados del Excel (con límite aplicado): 50
Exitosos: 24/50
Omitidos por género no soportado: 26
  - DNI 48376941: Valor de género 'No binario' no está entre las opciones...
  ...
Omitidos por resume (ya registrados antes): 0
Fallidos: 0
```

## Programar en Windows Task Scheduler

1. Abre **Programador de tareas** (`taskschd.msc`).
2. **Crear tarea básica** → nombre: `PeopleSync RPA - Registro de Ingresos`.
3. **Desencadenador**: elige la frecuencia deseada (ej. diaria a una hora fija).
4. **Acción**: "Iniciar un programa".
   - **Programa/script**: ruta completa a `run.bat`, por ejemplo:
     `D:\Joaquin\UP\2026-2\DataScience\HW1\1RPA\run.bat`
   - **Agregar argumentos** (opcional): `--headless`
   - **Iniciar en**: la carpeta del proyecto, por ejemplo:
     `D:\Joaquin\UP\2026-2\DataScience\HW1\1RPA`
5. En las propiedades de la tarea, pestaña **General**, marca "Ejecutar tanto
   si el usuario inició sesión como si no" si necesitas que corra sin sesión
   activa, y **"Ejecutar con los privilegios más altos"** si Chrome headless
   lo requiere en tu entorno.
6. Pestaña **Condiciones**: desmarca "Iniciar la tarea solo si el equipo está
   conectado a la corriente alterna" si se ejecutará en un laptop.
7. Guarda y prueba con **Ejecutar** desde el propio Programador de tareas;
   revisa `logs/` para confirmar que corrió correctamente.

`run.bat` ya se encarga de: ubicarse en la carpeta correcta (`cd /d %~dp0`),
activar `venv` si existe, ejecutar `run_bot.py` reenviando los argumentos, y
devolver el código de salida (0 = todo exitoso o solo omisiones esperadas,
1 = hubo registros fallidos) para que Task Scheduler pueda detectar fallos.

## Estructura del proyecto

```
1RPA/
├── src/
│   ├── config.py          # Config (.env + argparse), sin valores hardcodeados
│   ├── logger_setup.py    # Logging a consola + archivo con timestamp
│   ├── data_loader.py     # Lectura/normalización del Excel, mapeo de género
│   ├── driver_factory.py  # Construcción del WebDriver (webdriver-manager + fallback)
│   ├── form_page.py       # Page Object del formulario PeopleSync
│   ├── state_store.py     # Persistencia del modo resume (DNIs ya registrados)
│   └── main.py            # Orquestador del flujo completo
├── logs/                  # Logs de ejecución (ignorado por git, con .gitkeep)
├── screenshots/           # Capturas de error (ignorado por git, con .gitkeep)
├── state/                 # Estado de resume (ignorado por git, con .gitkeep)
├── run_bot.py             # Punto de entrada: python run_bot.py [opciones]
├── run.bat                # Wrapper para ejecución manual / Task Scheduler
├── requirements.txt       # Dependencias con versiones fijadas
├── .env.example           # Plantilla de configuración documentada
├── .gitignore
└── README.md
```

## Logging y evidencias

- Cada corrida genera un archivo `logs/registro_AAAAMMDD_HHMMSS.log` con
  timestamp por línea, nivel (INFO/WARNING/ERROR) y mensaje.
- Se loguea cada registro individualmente (éxito, omisión u error), más un
  resumen final.
- Ante cualquier excepción durante el llenado o registro de un empleado, se
  guarda una captura de pantalla en `screenshots/error_<DNI>_<timestamp>.png`
  antes de continuar con el siguiente registro.

## Manejo de errores y modo resume

- Cada registro se procesa dentro de su propio `try/except`: un fallo en un
  empleado **no detiene el lote**. Se loguea el error, se toma screenshot, se
  limpia el formulario (botón "Limpiar") y se continúa con el siguiente.
- La verificación de alta usa `WebDriverWait` (no `time.sleep`) esperando a
  que **el contador incremente Y** la última fila de la tabla tenga el DNI
  esperado, antes de pasar al siguiente registro.
- **Modo resume** (`RESUME=true` por defecto): el bot guarda en
  `state/registrados.json` los DNIs registrados exitosamente. Si el script se
  interrumpe o se corre dos veces, los DNIs ya confirmados se omiten
  automáticamente (evita duplicados). Usar `--no-resume` para forzar
  reprocesar todo desde cero.
- **Omisiones por dato no soportado** (ej. género fuera del catálogo del
  formulario) se reportan por separado de los "fallidos" — no son errores del
  bot, sino limitaciones del formulario respecto al dataset de origen.

## Troubleshooting

**`SessionNotCreatedException` o error de versión de chromedriver**
Actualiza Chrome o borra la caché de `webdriver-manager` en
`%USERPROFILE%\.wdm` para forzar una nueva descarga. Alternativamente, define
`CHROMEDRIVER_PATH` en `.env` apuntando a un `chromedriver.exe` que coincida
con tu versión de Chrome (revisa tu versión en `chrome://version`).

**El bot no encuentra el Excel**
Verifica que `EXCEL_PATH` en `.env` sea correcto y relativo a la carpeta
desde donde se ejecuta el script (o usa una ruta absoluta). También puedes
pasar `--excel "C:\ruta\completa\archivo.xlsx"`.

**Quiero ver qué hace el bot paso a paso**
Corre con `--no-headless --limit 1` para ver el navegador y observar un solo
registro completo.

**El bot corre pero marca "Fallidos" en algunos registros**
Revisa `logs/registro_*.log` para el mensaje de error específico y la
screenshot correspondiente en `screenshots/`. Los motivos más comunes son
datos que no calzan con las opciones exactas del `<select>` correspondiente
(la comparación normaliza espacios/mayúsculas/acentos, pero un valor
totalmente distinto no podrá mapearse).

**Quiero reprocesar todo desde cero**
Borra `state/registrados.json` (o usa `--no-resume`) para que el bot no
salte ningún DNI.

**Windows Task Scheduler no ejecuta la tarea**
Confirma que la ruta en "Iniciar en" apunta a la carpeta del proyecto (no
solo la ruta de `run.bat`), y que la cuenta configurada tiene permisos para
ejecutar procesos interactivos si usas `--no-headless`. Para tareas
desatendidas, usa siempre `--headless`.
