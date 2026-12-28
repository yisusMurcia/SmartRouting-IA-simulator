
# Modelo de aprendizaje automático

## Objetivo y características

El modelo estima `travel_time` a partir de `hour`, `weather` y `street_length`. `Model.phi` transforma cada registro en un vector de características y la predicción es el producto escalar de ese vector por los pesos aprendidos:

- `hour_grade_0`: constante `1`.
- `hour_grade_1` y `hour_grade_2`: `hour / 24` y `(hour / 24)²`.
- `street_length`: longitud dividida entre 1000.
- Una característica para el clima observado: `street_length / 1000 * hour`, bajo una clave con el nombre del clima.

El vector de pesos conserva el orden de las características derivado de los datos. Los pesos y el error del modelo se guardan en `data/model.json`.

## Datos y algoritmo de entrenamiento

`data/roadTime.json` contiene los registros del entrenamiento. Cada registro conserva los valores de entrada (`hour`, `weather`, `street_length`) y el valor real objetivo (`travel_time`). Al cargar los datos, `loadData` separa las entradas `x_real` del objetivo `y_real` (`travel_time`); la retroalimentación agrega el registro completo al archivo.

Cada reentrenamiento vuelve a cargar todos los registros del archivo y comienza con pesos en cero; no actualiza los pesos incrementalmente con RLS. Del conjunto cargado, el 80 % inicial se usa para entrenar y el 20 % final para la métrica de prueba. El optimizador es descenso de gradiente estocástico: recorre los ejemplos durante 500 épocas, con tasa de aprendizaje `0.01 / sqrt(iterations)` y regularización L2 de `0.9`. Los registros mantienen el orden del archivo.

No hay detección ni tratamiento especial de valores atípicos: cada registro recibido se agrega a los datos y participa en el siguiente entrenamiento. Por tanto, un valor extremo puede afectar los pesos y el error calculado.

## Disparador de reentrenamiento

El endpoint `POST /api/model-feedback/` calcula el error cuadrático de cada retroalimentación `(predicho - real)²`. Una ventana móvil en memoria conserva los últimos 10 errores y calcula su media (MSE; no MAE ni RMSE). El reentrenamiento se dispara cuando esa media supera el error del modelo multiplicado por `1.2`, es decir, un margen de tolerancia del 20 %.

El error de referencia guardado por el entrenamiento es el MSE calculado sobre el tramo de prueba. La ventana es global al proceso y no se persiste. No existe cooldown: cada solicitud vuelve a evaluar el disparador, por lo que puede provocar otro entrenamiento si la condición sigue cumpliéndose.

## Archivos relacionados

- `models/model.py`: construcción de características y predicción.
- `models/trainModel.py`: carga, entrenamiento, registro de métricas y persistencia.
- `models/linearRegression.py` y `optimizers/StochasticGradientDescent.py`: función de pérdida y optimizador.
- `api/routes/model_feedback.py`: disparador y actualización del modelo.
- `data/roadTime.json`: registros de entrenamiento y retroalimentación.
- `data/model.json`: pesos y MSE del modelo persistido.
