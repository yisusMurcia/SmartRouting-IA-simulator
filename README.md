# SmartRouting IA Simulator

SmartRouting IA Simulator es una aplicación Python para simular la asignación de envíos y la planificación de rutas. Combina:

- predicción de tiempos de viaje con regresión lineal;
- cálculo de rutas óptimas con A*;
- simulación de accidentes y bloqueos con Expectimax;
- asignación de envíos a vehículos con restricciones de capacidad y combustible; y
- una API HTTP creada con FastAPI.

## Tecnologías

- Python 3.14 o compatible
- FastAPI y Uvicorn
- SQLModel y SQLite
- NumPy
- Pytest

## Requisitos previos

- Python 3.10 o superior
- `pip`
- Git

## Instalación

Desde PowerShell en la raíz del proyecto:

```powershell
git clone https://github.com/yisusMurcia/SmartRouting-IA-simulator.git
cd .\SmartRouting-IA-simulator

py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements_dev.txt
```

Para trabajar en el proyecto, instala las dependencias de desarrollo con `requirements_dev.txt` en lugar de `requirements.txt`. Este archivo también instala las dependencias principales.

Si PowerShell impide ejecutar el script de activación, habilita los scripts solo para la sesión actual:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

En Linux o macOS:

```bash
git clone https://github.com/yisusMurcia/SmartRouting-IA-simulator.git
cd SmartRouting-IA-simulator
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements_dev.txt
```

## Ejecución

Inicia el servidor de desarrollo desde la raíz del repositorio:

```powershell
uvicorn main:app --reload
```

La API estará disponible en:

- documentación interactiva Swagger: <http://127.0.0.1:8000/docs>
- documentación ReDoc: <http://127.0.0.1:8000/redoc>
- estado básico: <http://127.0.0.1:8000/>

Al iniciar la aplicación se cargan las rutas y el modelo de predicción. Si los datos o el vector del modelo han cambiado, el sistema recalcula y guarda el modelo en `data/model.json`. SQLModel crea las tablas de SQLite necesarias en `database.sqlite`.

## Pruebas

Ejecuta la suite automatizada desde la raíz del proyecto:

```powershell
pytest
```

## Uso de la API

Resumen de los endpoints disponibles:

| Método | Ruta | Propósito |
|---|---|---|
| GET | `/` | Comprobar que el backend está funcionando. |
| GET | `/api/drivers/` | Listar conductores. |
| POST | `/api/drivers/` | Registrar un conductor. |
| GET | `/api/vehicles/` | Listar vehículos. |
| GET | `/api/vehicles/{license_plate}` | Consultar un vehículo por placa. |
| POST | `/api/vehicles/` | Registrar un vehículo. |
| GET | `/api/schedules/{day}/drivers/{driver_id}` | Consultar los horarios de un conductor para una fecha. |
| GET | `/api/schedules/{day}/vehicles/{license_plate}` | Consultar los horarios de un vehículo para una fecha. |
| POST | `/api/schedules/` | Crear un horario. |
| GET | `/api/roads/{day}/drivers/{driver_id}` | Consultar las rutas asignadas a un conductor para una fecha. |
| GET | `/api/roads/{day}/vehicles/{license_plate}` | Consultar las rutas asignadas a un vehículo para una fecha. |
| POST | `/api/roads/` | Crear una ruta para un horario. |
| POST | `/api/roads/assign/{day}` | Asignar paquetes a los horarios disponibles y generar las rutas del día. |
| GET | `/api/packages/` | Listar paquetes. |
| GET | `/api/packages/{package_id}` | Consultar un paquete por identificador. |
| POST | `/api/packages/` | Registrar un paquete. |
| POST | `/api/model-feedback/` | Enviar el tiempo real de un trayecto y actualizar el modelo si es necesario. |

### Retroalimentación del modelo

Envía un registro con la misma estructura que los elementos de `data/roadTime.json`:

```powershell
Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:8000/api/model-feedback/" `
  -ContentType "application/json" `
  -Body '{"hour":14,"weather":"rainy","street_length":985.7,"travel_time":3.41}'
```

La respuesta HTTP es `201` y su cuerpo es un booleano JSON. `true` indica que el error cuadrático promedio de las últimas 10 retroalimentaciones superó en más de un 20 % el error del modelo; en ese caso el registro se agrega a los datos de entrenamiento y el modelo se vuelve a entrenar. `false` indica que no fue necesario reentrenarlo.

## Estructura del proyecto

```text
api/                        Endpoints y dependencias de FastAPI
data/                       Grafos, coordenadas, datos de entrenamiento y modelo
db/                         Modelos y configuración de SQLModel/SQLite
decisionTheory/              Expectimax y asignación por satisfacción de restricciones
models/                     Modelo y regresión lineal
optimizers/                 Descenso de gradiente estocástico
routing/                    A*, heurísticas y carga del grafo
test/                       Pruebas con Pytest
Docs/                       Arquitectura y documentación técnica
logs/                       Registro de entrenamiento
main.py                     Punto de entrada de la aplicación
requirements.txt            Dependencias Python
requirements_dev.txt        Dependencias de desarrollo y dependencias principales
```

## Documentación

- [Arquitectura del sistema](docs/Architecture.md)
- [Modelo de aprendizaje automático](docs/ml.md)
- [Modelo de base de datos](docs/database.md)
- [Historial de cambios](docs/Changelog.md)
- [Decisión de diseño: ubicación independiente](docs/decisions/0001-indepent-location-entity.md)

## Datos y persistencia

Los datos se almacenan en archivos JSON dentro de `data/` y en una base SQLite:

- `data/cityGraph.json`: grafo de rutas y probabilidades de incidentes.
- `data/coordinates.json`: coordenadas usadas por la heurística.
- `data/roadTime.json`: datos históricos de tiempo de viaje.
- `data/model.json`: pesos del modelo entrenado.
- `database.sqlite`: base de datos creada por SQLModel.
