from fastapi import FastAPI
from fastapi import Depends
from fastapi import Form
from fastapi.responses import HTMLResponse
from fastapi.responses import RedirectResponse

from sqlalchemy.orm import Session

from app.database import Base
from app.database import engine
from app.database import get_db

from app import models

Base.metadata.create_all(bind=engine)

app = FastAPI()

def render_location_tree(
    locations,
    parent_id=None
):

    children = [
        location
        for location in locations
        if location.parent_id == parent_id
    ]

    if not children:
        return ""

    html = "<ul>"

    for child in children:

        html += f"""
        <li>
            <details open>
                <summary>{child.name}</summary>
                {render_location_tree(
                    locations,
                    child.id
                )}
            </details>
        </li>
        """

    html += "</ul>"

    return html

@app.get("/")
def home():
    return {
        "application": "Inventory System",
        "status": "Running"
    }


@app.get(
    "/locations",
    response_class=HTMLResponse
    )
def list_locations(
    db: Session = Depends(get_db)
):

    locations = db.query(
        models.Location
    ).all()

    parent_options = """
    <option value="">
    None (Root Location)
    </option>
    """

    for location in locations:
        parent_options += (
            f'<option value="{location.id}">'
            f'{location.name}'
            '</option>'
        )


    html = """
    <h1>Locations</h1>
    """

    html += render_location_tree(
	locations
    )

    html += f"""
    </ul>

    <h2>Add Location</h2>

    <form method="post">

        <input
            type="text"
            name="name"
            placeholder="Location Name"
            required
        >

        <br><br>

        <select name="parent_id">
            {parent_options}
        </select>

        <br><br>

        <button type="submit">
            Save
        </button>

    </form>
    """

    return html



@app.post("/locations")
def create_location(
    name: str = Form(...),
    parent_id: str = Form(""),
    db: Session = Depends(get_db)
    ):

    location = models.Location(
        name=name,
        parent_id=int(parent_id)
        if parent_id
        else None
    )

    db.add(location)
    db.commit()

    return RedirectResponse(
    url="/locations",
    status_code=303
)
