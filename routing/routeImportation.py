import json
import os

def getRoutes():
    graph_path = os.path.join(os.path.dirname(__file__), "..", "data", "cityGraph.json")
    with open(graph_path, "r", encoding="utf-8") as f:
        routes = json.load(f)
    return routes