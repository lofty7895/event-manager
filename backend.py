from fastapi import FastAPI,Depends,HTTPException,File,Form,UploadFile,Header
from pydantic import ValidationError
from database_connector import get_db
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from datetime import date,time,datetime
import database_schema
from data_validator import EventIn,EventOut,OrganisersCreate,OrganisersOut,EventUpdate
from random import randint
from auth import router as auth_router,get_current_user,shared_client,URL
from access import role_for
import logging
from io import BytesIO
from uuid import uuid4
from PIL import Image
from student_import import MAX_FILE_BYTES, parse_students
import os
from supabase import ClientOptions,create_client

EVENT_IMAGE_BUCKET="event-images"
MAX_IMAGE_BYTES=5*1024*1024
MAX_EVENT_IMAGES=3

app=FastAPI()
app.include_router(auth_router)
Events=database_schema.events
Organisers=database_schema.organisers

def remove_event_images(paths):
    if paths:
        try:
            shared_client.storage.from_(EVENT_IMAGE_BUCKET).remove(paths)
        except:
            logging.exception("Could not remove event images: %s",paths)

def upload_event_images(images,*,user_id: str,authorization: str):
    if not images:
        return []

    validated=[]
    for upload in images:
        data=upload.file.read(MAX_IMAGE_BYTES+1)
        if len(data)>MAX_IMAGE_BYTES:
            raise HTTPException (413,"Each image must be 5 MB or smaller")

        try:
            with Image.open(BytesIO(data)) as image:
                if image.format not in {"JPEG","PNG"}:
                    raise HTTPException(415,"Choose JPEG,JPG,PNG images")
                if image.width * image.height>20_000_000:
                    raise HTTPException(413,"Image dimensions are too large")
                image.load()
                extension,mime_type= (
                    ("jpg","image/jpeg")
                    if image.format =="JPEG"
                    else ("png","image/png")
                )
        except(OSError,ValueError,Image.DecompressionBombError) as exc:
            raise HTTPException(422,"One of the selected images is unreadable") from exc

        validated.append((data,extension,mime_type))

    api_key=os.environ["SUPABASE_SERVICE_KEY"]
    upload_client=create_client(URL,api_key,options=ClientOptions(headers={"Authorization":authorization}) )
    bucket=upload_client.storage.from_(EVENT_IMAGE_BUCKET)
    folder=f"{user_id}/{uuid4().hex}"
    paths=[]

    try:
        for index,(data,extension,mime_type) in enumerate(validated,start=1):
            path=f"{folder}/{index}.{extension}"
            paths.append(path)
            bucket.upload(
                path=path,
                file=data,
                file_options={"content-type":mime_type,"upsert":"false"}
            )
    except Exception as exc:
        logging.exception("Event image upload failed")
        remove_event_images(paths)
        raise HTTPException(502,"Image upload failed. Please try again") from exc

    return paths

def require_role(*allowed):
    def checker(user=Depends(get_current_user),db: Session=Depends(get_db),authorization: str | None=Header(default=None)):
        role,organiser=role_for(db,user.email)
        if role not in allowed:
            raise HTTPException(status_code=403,detail="You do not have permission to do this")
        return {"user":user,"role":role,"organiser":organiser,"authorization": authorization}
    return checker

@app.get("/me")
def me(ctx=Depends(require_role("admin","organiser","student"))):
    organiser=ctx["organiser"]
    return {
        "email":ctx["user"].email,
        "role":ctx["role"],
        "organiser_id":organiser.id if organiser else None,
        "organiser_name":organiser.organiser_name if organiser else None
    }

def generate_unique_id(db,column):
    for i in range(100):
        unique_id=randint(10000,99999)
        db_count=db.query(column).filter(column==unique_id).first()
        if not db_count:
            return unique_id
    raise RuntimeError("No Free IDs Left")

@app.post("/Post_event",response_model=EventOut)
def post_event(event_json: str=Form(...),images: list[UploadFile] | None = File(default=None),ctx=Depends(require_role("organiser","admin")), db: Session = Depends(get_db)):

    try:
        event=EventIn.model_validate_json(event_json)
    except ValidationError as exc:
        raise HTTPException(422,"Check the event details") from exc

    images=images or []
    if len(images)>MAX_EVENT_IMAGES:
        raise HTTPException(422,"An event can have at most three images")
    
    organiser=ctx["organiser"]

    if ctx["role"]=="admin":
        matches = (
                db.query(Organisers).filter(func.lower(Organisers.organiser_name) == event.organiser.lower()).limit(2).all()
        )
    
        if len(matches)==0:
            raise HTTPException(status_code=404,detail="Organiser not found")
        if len(matches)>1:
            raise HTTPException(status_code=409,detail="More than one organiser has that name")
        organiser=matches[0]

    organiser=db.get(
        Organisers,
        organiser.id,
        with_for_update=True,
        populate_existing=True
    )

    if organiser is None:
        raise HTTPException(404, "Organiser no longer exists")
    
    data = event.model_dump(exclude={"organiser_id","event_id","organiser"})
        
    new_paths = []
    db_event = Events(
        **data,
        organiser_id=organiser.id,
        organiser=organiser.organiser_name,
    )

    try:
        for attempts in range(3):
            db_event.event_id = generate_unique_id(db, Events.event_id)

            try:
                with db.begin_nested():
                    db.add(db_event)
                    db.flush()
            except IntegrityError as exc:
                sql_state = getattr(exc.orig, "sqlstate", None)
                diagnostics = getattr(exc.orig, "diag", None)
                constraint_name = getattr(diagnostics, "constraint_name", None)

                if sql_state == "23505" and constraint_name == "events_pkey":
                    continue
                raise
            break
        else:
            raise HTTPException(409, "Could not find a free event ID. Please try again.")

        new_paths = upload_event_images(images,user_id=str(ctx["user"].id),authorization=ctx["authorization"])
        db_event.image_paths = new_paths
        db.commit()

    except IntegrityError as exc:
        db.rollback()
        remove_event_images(new_paths)
        raise HTTPException(
            409, "The event could not be saved. Refresh and try again."
        ) from exc

    except HTTPException:
        db.rollback()
        raise

    return db_event

#to view all events
@app.get("/all_Events")
def get_all_events(db: Session=Depends(get_db)):
    all_events=db.query(database_schema.events).all()
    return all_events

@app.post("/students/import")
def import_students(
    file: UploadFile = File(...),
    preview: bool = Form(True),
    ctx=Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    content = file.file.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(413, "The file must be 5 MB or smaller.")
    try:
        rows, duplicates = parse_students(file.filename or "", content)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    students = database_schema.students
    if preview:
        existing = set(db.scalars(
            select(func.lower(students.email_id)).where(func.lower(students.email_id).in_(rows))
        ))
        added = [row for email, row in rows.items() if email not in existing]
    else:
        statement = (
            insert(students)
            .values(list(rows.values()))
            .on_conflict_do_nothing(index_elements=[func.lower(students.email_id)])
            .returning(students.name, students.email_id)
        )
        try:
            added = [dict(row) for row in db.execute(statement).mappings()]
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "The student list could not be imported.") from exc

    return {"new_count": len(added), "skipped_count": duplicates + len(rows) - len(added)}


@app.post("/Register_organiser",response_model=OrganisersOut)
def register_organiser(organiser: OrganisersCreate,ctx=Depends(require_role("admin")), db: Session = Depends(get_db)):

    data = organiser.model_dump()
    data["email_id"]=data["email_id"].strip().lower()
    db_organiser = Organisers(**data)

    try:
        for _ in range(3):
            db_organiser.id = generate_unique_id(db, Organisers.id)

            try:
                with db.begin_nested():
                    db.add(db_organiser)
                    db.flush()
            except IntegrityError as exc:
                sql_state = getattr(exc.orig, "sqlstate", None)
                diagnostics = getattr(exc.orig, "diag", None)
                constraint_name = getattr(diagnostics, "constraint_name", None)

                if sql_state == "23505" and constraint_name == "organisers_pkey":
                    continue  # The savepoint rolled back. Try a new ID.
                raise  # Let the outer handler deal with the error.

            break  # The insert succeeded.
        else:
            raise HTTPException(409, "Could not find a free organiser ID. Please try again.")

        db.commit()

    except IntegrityError as exc:
        db.rollback()
        sql_state = getattr(exc.orig, "sqlstate", None)
        diagnostics = getattr(exc.orig, "diag", None)
        constraint_name = getattr(diagnostics, "constraint_name", None)

        if sql_state == "23505" and constraint_name == "organisers_email_id_key":
            raise HTTPException(409, "An organiser with this email already exists.") from exc
        raise

    except HTTPException:
        db.rollback()
        raise

    return db_organiser

@app.put("/Edit_event",response_model=EventOut)
def edit_event(Event_id: int,event_json: str=Form(...),images: list[UploadFile] | None=File(default=None),ctx=Depends(require_role("admin","organiser")),db: Session=Depends(get_db)):

    try:
        updated_values=EventUpdate.model_validate_json(event_json)
    except ValidationError as exc:
        raise HTTPException(422, "Check the event details") from exc
    db_event = (db.query(Events).filter(Events.event_id == Event_id).with_for_update().first())


    if db_event is None:
        raise HTTPException(status_code=404, detail="Event not found")

    if ctx["role"] == "organiser" and ctx["organiser"].id != db_event.organiser_id:
        raise HTTPException(status_code=403, detail="You can only edit your own events")

    images=images or []
    existing_paths=db_event.image_paths or []
    requested_removals=set(updated_values.remove_image_paths)

    if not requested_removals.issubset(existing_paths):
        raise HTTPException(409,"The images changed. Reopen the event and try again")

    kept_paths=[path for path in existing_paths if path not in requested_removals]
    removed_paths=[path for path in existing_paths if path in requested_removals]

    if len(kept_paths) + len(images) > MAX_EVENT_IMAGES:
        raise HTTPException(422,"An event can have at most three images")

    changes= updated_values.model_dump(
        exclude_unset=True,
        exclude={"remove_image_paths"}
    )

    for field, value in changes.items():
        if value is None and field in {"name", "contacts", "organiser", "type"}:
            raise HTTPException(status_code=422, detail=f"{field} cannot be cleared")

        if field == "organiser":
            if ctx["role"] != "admin":
                continue

            new_owner = (
                db.query(Organisers)
                .filter(func.lower(Organisers.organiser_name) == value.lower())
                .first()
            )
            if new_owner is None:
                raise HTTPException(status_code=404, detail="Organiser not found")

            db_event.organiser_id = new_owner.id
            value = new_owner.organiser_name

        setattr(db_event, field, value)
    
    try:
        db.flush()
        new_paths=upload_event_images(images,user_id=str(ctx["user"].id),authorization=ctx["authorization"])
        db_event.image_paths=kept_paths+new_paths
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        remove_event_images(new_paths)
        raise HTTPException(409,"The event could not be updated") from exc
    except HTTPException:
        db.rollback()
        raise
    remove_event_images(removed_paths)
    return db_event

@app.put("/Edit_organiser_details",response_model=OrganisersOut)
def edit_organiser_details(Organiser_id: int,updated_values: OrganisersCreate,ctx=Depends(require_role("admin")),db: Session=Depends(get_db)):
    organiser=db.query(Organisers).filter(Organisers.id==Organiser_id).first()
    if organiser:
        for field,value in updated_values.model_dump(exclude_unset=True).items():
            if value is None:
                continue
            setattr(organiser,field,value)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(status_code=409,detail="An organiser with this email already exists")
        return organiser
    else:
        raise HTTPException(status_code=404,detail="organiser does not exist")

@app.put("/Delete_event")
def delete_event(Event_id: int,ctx=Depends(require_role("admin","organiser")),db: Session=Depends(get_db)):
    event=db.query(Events).filter(Events.event_id==Event_id).first()
    if event:
        if ctx["role"]=="organiser" and ctx["organiser"].id!=event.organiser_id:
            raise HTTPException(status_code=403,detail="You can only delete your own events")
        db.delete(event)
        db.commit()
        return "Event deleted successfully"
    else:
        raise HTTPException(status_code=404,detail="Event not found")
    
@app.put("/Delete_organiser")
def delete_organiser(Organiser_id: int,ctx=Depends(require_role("admin")),db: Session=Depends(get_db)):
    organiser=db.query(Organisers).filter(Organisers.id==Organiser_id).with_for_update().first()
    if organiser:
        count=db.query(Events).filter(Events.organiser_id==Organiser_id).count()
        if count:
            raise HTTPException(status_code=409,detail=f"This organiser still has {count} event(s). Delete or reassign them first.")
        db.delete(organiser)
        db.commit()
        return "organiser removed from database"
    else:
        raise HTTPException(status_code=404,detail="Organiser not found")

@app.get("/My_events")
def my_events(ctx=Depends(require_role("admin","organiser")),db: Session=Depends(get_db)):
    query=db.query(Events)
    if ctx["role"]=="organiser":
        query=query.filter(Events.organiser_id==ctx["organiser"].id)
    return query.order_by(Events.event_date,Events.event_time).all()

@app.get("/all_Organisers",response_model=list[OrganisersOut])
def get_all_organisers(ctx=Depends(require_role("admin")),db: Session=Depends(get_db)):
    return db.query(Organisers).order_by(func.lower(Organisers.organiser_name)).all()