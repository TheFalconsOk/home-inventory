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

from html import escape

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
                <a href="/locations/{child.id}/edit">Edit</a>
                <form
                    method="post"
                    action="/locations/{child.id}/delete"
                    onsubmit="return confirm('Are you sure you want to delete this location?');"
                    style="display:inline;"
>
                    <button type="submit">Delete</button>
                </form>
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

@app.get(
    "/locations/{location_id}/edit",
    response_class=HTMLResponse
)
def edit_location(
    location_id: int,
    db: Session = Depends(get_db)
):
    location = db.get(models.Location, location_id)

    if location is None:
        return HTMLResponse(
            content="<h1>Location not found</h1>",
            status_code=404
        )

    html = f"""
    <h1>Edit Location</h1>

    <form
        method="post"
        action="/locations/{location.id}/edit"
    >
        <label for="name">Location Name</label>

        <input
            type="text"
            id="name"
            name="name"
            value="{escape(location.name, quote=True)}"
            required
        >

        <button type="submit">Save Changes</button>
    </form>

    <a href="/locations">Cancel</a>
    """

    return html

@app.post("/locations/{location_id}/edit")
def save_location(
    location_id: int,
    name: str = Form(...),
    db: Session = Depends(get_db)
):
    location = db.get(models.Location, location_id)

    if location is None:
        return HTMLResponse(
            content="<h1>Location not found</h1>",
            status_code=404
        )

    new_name = name.strip()

    if not new_name:
        return HTMLResponse(
            content="<h1>Location name cannot be empty</h1>",
            status_code=400
        )

    location.name = new_name

    db.commit()

    return RedirectResponse(
        url="/locations",
        status_code=303
    )

@app.post("/locations/{location_id}/delete")
def delete_location(
    location_id: int,
    db: Session = Depends(get_db)
):
    location = db.get(models.Location, location_id)

    if location is None:
        return HTMLResponse(
            content="<h1>Location not found</h1>",
            status_code=404
        )

    child_exists = db.query(models.Location).filter(
        models.Location.parent_id == location_id
    ).first()

    if child_exists:
        return HTMLResponse(
            content="<h1>Cannot delete: location contains sub-locations.</h1>",
            status_code=409
        )

    box_exists = db.query(models.Box).filter(
        models.Box.location_id == location_id
    ).first()

    if box_exists:
        return HTMLResponse(
            content="<h1>Cannot delete: location contains boxes.</h1>",
            status_code=409
        )

    db.delete(location)
    db.commit()

    return RedirectResponse(
        url="/locations",
        status_code=303
    )