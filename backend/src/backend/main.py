from backend.app import create_app
from backend.composition import create_api

api = create_api()
app = create_app(api)
