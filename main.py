from fastapi import FastAPI
from contextlib import asynccontextmanager
from sqlmodel import Session
from models.trainModel import buildFeatureVector
from routing.routeImportation import getRoutes
from api.routes.routes import router as router
from db.seed import charge_package_states, charge_vehicle_types, charge_city
from db.session import engine, init_db, close_db

async def load_data():
    app.state.model = buildFeatureVector()
    app.state.routes = getRoutes()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await load_data()
    init_db()
    with Session(engine) as session:
        charge_package_states(session)
        charge_vehicle_types(session)
        cities = set(app.state.routes.keys())
        charge_city(session, cities)
    yield
    close_db()
app = FastAPI(title="Mi Backend FastAPI", version="1.0.0", lifespan=lifespan)

app.include_router(
    router,
    prefix="/api",
)

@app.get("/")
def home():
    return {"mensaje": "¡Backend funcionando con éxito!"}