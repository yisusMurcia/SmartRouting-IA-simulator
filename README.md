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
python -m pip install -r requirements.txt
```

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
python -m pip install -r requirements.txt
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
- asignaciones: <http://127.0.0.1:8000/api/assignments/>

Al iniciar la aplicación se cargan las rutas y el modelo de predicción. Si los datos o el vector del modelo han cambiado, el sistema recalcula y guarda el modelo en `data/model.json`. SQLModel crea las tablas de SQLite necesarias en `database.sqlite`.

## Pruebas

Ejecuta la suite automatizada desde la raíz del proyecto:

```powershell
pytest
```

## Uso de la API

La ruta principal de asignaciones acepta solicitudes `GET`:

```powershell
curl http://127.0.0.1:8000/api/assignments/
```

La respuesta relaciona el identificador de cada vehículo con los identificadores de los envíos asignados.

## Estructura del proyecto

```text
api/                        Endpoints y dependencias de FastAPI
data/                       Grafos, coordenadas, datos de entrenamiento y modelo
db/                         Modelos y configuración de SQLModel/SQLite
decisionTeory/              Expectimax y asignación por satisfacción de restricciones
models/                     Modelo y regresión lineal
optimizers/                 Descenso de gradiente estocástico
routing/                    A*, heurísticas y carga del grafo
test/                       Pruebas con Pytest
Docs/                       Arquitectura y documentación técnica
logs/                       Registro de entrenamiento
main.py                     Punto de entrada de la aplicación
requirements.txt            Dependencias Python
```

## Documentación

- [Arquitectura del sistema](Docs/Architecture.md)
- [Modelo de base de datos](Docs/database.md)
- [Diagrama entidad-relación](Docs/img/erd_diagram.png)
- [Historial de cambios](Docs/Changelog.md)
- [Decisión de diseño: ubicación independiente](Docs/decisions/0001-indepent-location-entity.md)

## Datos y persistencia

Los datos se almacenan en archivos JSON dentro de `data/` y en una base SQLite:

- `data/cityGraph.json`: grafo de rutas y probabilidades de incidentes.
- `data/coordinates.json`: coordenadas usadas por la heurística.
- `data/roadTime.json`: datos históricos de tiempo de viaje.
- `data/model.json`: pesos del modelo entrenado.
- `database.sqlite`: base de datos creada por SQLModel.

No es necesario inicializar manualmente SQLite; `lifespan` crea las tablas al iniciar la aplicación.
