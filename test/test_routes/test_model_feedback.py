import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from api.routes import model_feedback


ROAD_TIME_DATA = json.loads(
    (Path(__file__).resolve().parents[2] / "data" / "roadTime.json").read_text(
        encoding="utf-8"
    )
)["traffic_data"]


@pytest.mark.parametrize("feedback", ROAD_TIME_DATA)
def test_model_feedback_triggers_retraining(client, feedback, monkeypatch):
    model = Mock()
    model.wDotPhi.return_value = 100
    model.get_model_error.return_value = 0.01
    client.app.state.model = model

    retrained_model = Mock()
    update_data = Mock()
    train_model = Mock(return_value=retrained_model)
    monkeypatch.setattr(model_feedback, "update_data", update_data)
    monkeypatch.setattr(model_feedback, "trainModel", train_model)

    response = client.post("/api/model-feedback/", json=feedback)

    assert response.status_code == 201
    assert response.json() is True
    model.wDotPhi.assert_called_once_with(feedback)
    update_data.assert_called_once_with(feedback)
    train_model.assert_called_once_with()
    assert client.app.state.model is retrained_model
