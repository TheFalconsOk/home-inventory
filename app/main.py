from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from app.database import Base, engine
from app import models

Base.metadata.create_all(bind=engine)

app = FastAPI()


@app.get("/", response_class=HTMLResponse)
def home():

    return """
    <html>
        <head>
            <title>Inventory System</title>
        </head>

        <body>
            <h1>Household Inventory</h1>

            <ul>
                <li><a href="/locations">Locations</a></li>
                <li><a href="/boxes">Boxes</a></li>
                <li><a href="/products">Products</a></li>
                <li><a href="/search">Search</a></li>
            </ul>

        </body>
    </html>
    """
