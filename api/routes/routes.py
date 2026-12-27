from fastapi import APIRouter
from api.routes.drivers import router as drivers_router
from api.routes.roads import router as roads_router
from api.routes.schedule import router as schedule_router
from api.routes.vehicle import router as vehicles_router
from api.routes.package import router as package_router
from api.routes.model_feedback import router as model_feedback_router

router = APIRouter()

router.include_router(drivers_router, prefix="/drivers", tags=["Drivers"])
router.include_router(vehicles_router, prefix="/vehicles", tags=["Vehicles"])
router.include_router(schedule_router, prefix="/schedules", tags=["Schedules"])
router.include_router(roads_router, prefix="/roads", tags=["Routes"])
router.include_router(package_router, prefix="/packages", tags=["Packages"])
router.include_router(model_feedback_router, prefix="/model-feedback", tags=["Model Feedback"])