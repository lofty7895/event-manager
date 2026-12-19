from fastapi import FastAPI,Depends,HTTPException
from database_connector import get_db
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from datetime import date,time,datetime
import database_schema
from data_validator import EventIn,EventOut,OrganisersCreate,OrganisersOut,EventUpdate
from random import randint
from auth import router as auth_router,get_current_user
from access import role_for

app=FastAPI()
app.include_router(auth_router)
Events=database_schema.events
Organisers=database_schema.organisers

def require_role(*allowed):
    def checker(user=Depends(get_current_user),db: Session=Depends(get_db)):
        role,organiser=role_for(db,user.email)
        if role not in allowed:
            raise HTTPException(status_code=403,detail="You do not have permission to do this")
        return {"user":user,"role":role,"organiser":organiser}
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
def post_event(event: EventIn,ctx=Depends(require_role("organiser","admin")), db: Session = Depends(get_db)):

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
    
    data = event.model_dump(exclude={"organiser_id","event_id","organiser"})
        

    db_event = database_schema.events(
        **data,
        event_id=generate_unique_id(db, database_schema.events.event_id),
        organiser_id=organiser.id,
        organiser=organiser.organiser_name
    )

    db.add(db_event)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The event could not be saved. Refresh and try again.",
        )

    return db_event

#to view all events
@app.get("/all_Events")
def get_all_events(db: Session=Depends(get_db)):
    all_events=db.query(database_schema.events).all()
    return all_events

@app.post("/Register_organiser",response_model=OrganisersOut)
def register_organiser(organiser: OrganisersCreate,ctx=Depends(require_role("admin")), db: Session = Depends(get_db)):

    data = organiser.model_dump()
    data["email_id"]=data["email_id"].strip().lower()
    db_organiser = Organisers(
        **data,
        id=generate_unique_id(db, database_schema.organisers.id)
        )
    db.add(db_organiser)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409,detail="An organiser with this email already exists")
    return db_organiser

@app.put("/Edit_event",response_model=EventOut)
def edit_event(Event_id: int,updated_values: EventUpdate,ctx=Depends(require_role("admin","organiser")),db: Session=Depends(get_db)):
    db_event=db.query(Events).filter(Events.event_id==Event_id).first()

    if ctx["role"]=="organiser" and ctx["organiser"].id!=db_event.organiser_id:
        raise HTTPException(status_code=403,detail="You can only edit your own events")
    
    if db_event:
        for field,value in updated_values.model_dump(exclude_unset=True).items():
            if field=="organiser":
                if ctx["role"]!="admin":
                    continue
                new_owner=db.query(Organisers).filter(func.lower(Organisers.organiser_name)==value.lower()).first()
                if new_owner:
                    db_event.organiser_id=new_owner.id
                    value=new_owner.organiser_name
                else:
                    raise HTTPException(detail="Organiser not found",status_code=404)
            if value is None and field in {"name","contacts","organiser","type"}:
                raise HTTPException(
                    status_code=422,
                    detail=f"{field} cannot be cleared"
                )
            setattr(db_event,field,value)
        db.commit()
        return db_event
    else:
        raise HTTPException(detail="event not found",status_code=404)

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
    organiser=db.query(Organisers).filter(Organisers.id==Organiser_id).first()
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