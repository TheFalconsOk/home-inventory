from fastapi import FastAPI
from fastapi import Depends
from fastapi import Form
from fastapi.responses import HTMLResponse
from fastapi.responses import RedirectResponse
from fastapi import UploadFile, File
from fastapi.staticfiles import StaticFiles

from sqlalchemy.orm import Session

from app.database import Base
from app.database import engine
from app.database import get_db

from app import models

from html import escape

from pathlib import Path
from io import BytesIO
from PIL import Image, UnidentifiedImageError

import uuid

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.mount(
    "/uploads",
    StaticFiles(directory="uploads"),
    name="uploads"
)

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

@app.get("/boxes", response_class=HTMLResponse)
def list_boxes(
    db: Session = Depends(get_db)
):
    boxes = db.query(models.Box).all()
    locations = db.query(models.Location).all()

    html = """
    <h1>Storage Boxes</h1>
    <h2>Existing Boxes</h2>
    <ul>
    """
  
    for box in boxes:
        location = db.get(models.Location, box.location_id)

        location_name = (
            location.name
            if location is not None
            else "Unknown Location"
        )

        photo_html = ""

        if box.photo_path is not None:
            photo_html = (
                f'<img src="{escape(str(box.photo_path), quote=True)}" '
                f'alt="Photograph of {escape(str(box.name), quote=True)}" '
                f'width="120" '
                f'style="display:block; margin:8px 0;">'
            )
        
        html += (
            f"<li>"
            f"{photo_html}"
            f"{escape(box.name)} "
            f"- {escape(location_name)}"
            f'<a href="/boxes/{box.id}/edit">Edit</a>'
            f'<form method="post" action="/boxes/{box.id}/delete" '
            f'onsubmit="return confirm(\'Delete this empty box?\');" '
            f'style="display:inline; margin-left:12px;">'
            f'<button type="submit">Delete</button>'
            f'</form>'
            f"</li>"
        )
    html += """
    </ul>
    <h2>Create New Box</h2>
    <form method="post" action="/boxes">
        <label for="name">Box Name</label>
        <input
            type="text"
            id="name"
            name="name"
            required
        >

        <label for="location_id">Location</label>
        <select id="location_id" name="location_id" required>
    """

    for location in locations:
        html += (
            f'<option value="{location.id}">'
            f'{escape(location.name)}'
            '</option>'
        )

    html += """
        </select>

        <label for="notes">Notes</label>
        <textarea id="notes" name="notes"></textarea>

        <button type="submit">Create Box</button>
    </form>

    <p><a href="/locations">Manage Locations</a></p>
    """

    return html

@app.post("/boxes")
def create_box(
    name: str = Form(...),
    location_id: int = Form(...),
    notes: str = Form(""),
    db: Session = Depends(get_db)
):
    # Validate the box name
    name = name.strip()

    if not name:
        return HTMLResponse(
            content="<h1>Box name cannot be empty</h1>",
            status_code=400
        )

    # Check that the selected location exists
    location = db.get(models.Location, location_id)

    if location is None:
        return HTMLResponse(
            content="<h1>Invalid location selected</h1>",
            status_code=400
        )

    # Generate a permanent NFC identifier
    nfc_id = uuid.uuid4().hex

    # Create the box record
    new_box = models.Box(
        name=name,
        location_id=location_id,
        notes=notes.strip(),
        nfc_id=nfc_id
    )

    db.add(new_box)
    db.commit()

    return RedirectResponse(
        url="/boxes",
        status_code=303
    )

@app.get(
    "/boxes/{box_id}/edit",
    response_class=HTMLResponse
)
def edit_box(
    box_id: int,
    db: Session = Depends(get_db)
):
    box = db.get(models.Box, box_id)

    if box is None:
        return HTMLResponse(
            content="<h1>Box not found</h1>",
            status_code=404
        )

    locations = db.query(models.Location).all()

    location_options = ""

    for location in locations:
        selected = (
            "selected"
            if location.id == box.location_id
            else ""
        )

        location_options += (
            f'<option value="{location.id}" {selected}>'
            f'{escape(location.name)}'
            '</option>'
        )

    html = f"""
    <h1>Edit Box</h1>

    <form 
        method="post"
        action="/boxes/{box.id}/edit"
        enctype="multipart/form-data"
        >
        <label for="name">Box Name</label>
        <input
            type="text"
            id="name"
            name="name"
            value="{escape(box.name, quote=True)}"
            required
        >

        <p>
            <label for="location_id">Location</label>
            <select id="location_id" name="location_id">
                {location_options}
            </select>
        </p>

        <p>
            <label for="notes">Notes</label>
            <textarea id="notes" name="notes">{escape(box.notes or "")}</textarea>
        </p>
        <p>
            <label for="photo">Box Photograph</label>
            <input
                type="file"
                id="photo"
                name="photo"
                accept="image/jpeg,image/png,image/webp"
            >
        </p>
        <button type="submit">Save Changes</button>
    </form>

    <p><a href="/boxes">Cancel</a></p>
    """

    return html

@app.post("/boxes/{box_id}/edit")
async def save_box(
    box_id: int,
    name: str = Form(...),
    location_id: int = Form(...),
    notes: str = Form(""),
    photo: UploadFile | None = File(None),
    db: Session = Depends(get_db)
):
    box = db.get(models.Box, box_id)

    if box is None:
        return HTMLResponse(
            content="<h1>Box not found</h1>",
            status_code=404
        )

    new_name = name.strip()

    if not new_name:
        return HTMLResponse(
            content="<h1>Box name cannot be empty</h1>",
            status_code=400
        )

    location = db.get(models.Location, location_id)

    if location is None:
        return HTMLResponse(
            content="<h1>Invalid location selected</h1>",
            status_code=400
        )

    new_photo_path = None
    destination = None
    filename = None

    if photo is not None and photo.filename:
        data = await photo.read(5 * 1024 * 1024 + 1)

        if len(data) > 5 * 1024 * 1024:
            return HTMLResponse(
                content="<h1>Photograph exceeds 5 MB</h1>",
                status_code=400
            )

        try:
            with Image.open(BytesIO(data)) as image:
                if image.format not in ("JPEG", "PNG", "WEBP"):
                    return HTMLResponse(
                        content="<h1>Unsupported image format</h1>",
                        status_code=400
                    )

                image.load()

                if image.width * image.height > 20_000_000:
                    return HTMLResponse(
                        content="<h1>Image dimensions too large</h1>",
                        status_code=400
                    )

                image_format = image.format

        except (UnidentifiedImageError, OSError, ValueError):
            return HTMLResponse(
                content="<h1>Invalid photograph</h1>",
                status_code=400
            )

        extension = {
            "JPEG": ".jpg",
            "PNG": ".png",
            "WEBP": ".webp"
        }[image_format]

        filename = f"{uuid.uuid4().hex}{extension}"

        photo_directory = Path("uploads/boxes")
        photo_directory.mkdir(parents=True, exist_ok=True)

        destination = photo_directory / filename
        destination.write_bytes(data)

    if filename is not None:
        new_photo_path = f"/uploads/boxes/{filename}"
        
    box.name = new_name
    box.location_id = location_id
    box.notes = notes.strip()

    old_photo_path = box.photo_path

    if new_photo_path is not None:
        box.photo_path = new_photo_path

    try:
        db.commit()
    except Exception:
        db.rollback()

        if destination is not None:
            destination.unlink(missing_ok=True)

        raise

    if (
        new_photo_path is not None
        and destination is not None
        and old_photo_path is not None
    ):
        old_filename = Path(old_photo_path).name
        old_file = Path("uploads/boxes") / old_filename

        if old_file != destination:
            old_file.unlink(missing_ok=True)

    return RedirectResponse(
        url="/boxes",
        status_code=303
    )

@app.post("/boxes/{box_id}/delete")
def delete_box(
    box_id: int,
    db: Session = Depends(get_db)
):
    box = db.get(models.Box, box_id)

    if box is None:
        return HTMLResponse(
            content="<h1>Box not found</h1>",
            status_code=404
        )

    # Do not delete boxes containing inventory
    inventory_exists = db.query(models.Inventory).filter(
        models.Inventory.box_id == box_id
    ).first()

    if inventory_exists is not None:
        return HTMLResponse(
            content="<h1>Cannot delete: box contains inventory.</h1>",
            status_code=409
        )

    # Remember the photograph path before deletion
    photo_path = box.photo_path

    # Delete the database record
    db.delete(box)
    db.commit()

    # Remove the photograph only after successful deletion
    if photo_path is not None:
        photo_file = (
            Path("uploads/boxes") /
            Path(str(photo_path)).name
        )

        photo_file.unlink(missing_ok=True)

    return RedirectResponse(
        url="/boxes",
        status_code=303
    )