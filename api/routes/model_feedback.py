from fastapi import APIRouter, Request
from collections import deque
from models.model import Model
from models.trainModel import update_data, trainModel

router = APIRouter()

log = deque(maxlen=10)
eror_margin = 0.2

@router.post("/",
response_model=bool,
status_code=201,
tags=["Model Feedback"],
summary="Submit model feedback and compare predictions with actual results",
response_description="The result if the model must be retrained or not based on the feedback",
)
def feedback_model(feedback: dict, request: Request): #Same structure as the data/roadTime.js
    model :Model = request.app.state.model
    expected = feedback.get("travel_time")
    predicted = model.wDotPhi(feedback)
    log.append((predicted- expected)**2)

    actual_loss = sum(log)/len(log)
    if actual_loss > (1+ eror_margin) * model.get_model_error():
        update_data(feedback)
        request.app.state.model = trainModel()
        return True
    return False