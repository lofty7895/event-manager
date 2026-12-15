from datetime import date,datetime,timedelta,time
from database_schema import events

def convert_to_date(day,month,year):
    if None in (day,month,year):
        return None
    try:
        date_obj=date(int(year),int(month),int(day))
        return date_obj
    except (ValueError,TypeError):
        return None

def convert_to_time(hour,minutes,meridian):
    if None in (hour,minutes,meridian):
        return None
    try:
        time_obj=datetime.strptime(f"{hour}:{minutes} {meridian}","%I:%M %p").time()
        return time_obj
    except (TypeError,ValueError):
        return None

def parse_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None

def parse_time(value):
    if not value:
        return None
    for fmt in ("%H:%M:%S","%H:%M"):
        try:
            return datetime.strptime(str(value),fmt).time()
        except ValueError:
            pass
    return None
    

def pretty_time(t):
    if t:
        return t.strftime("%I:%M %p").lstrip("0")
    else:
        return "TBA"
def pretty_date(d):
    if d:
        return d.strftime("%d %B %Y, %A")
    else:
        return "TBA"
            
def when_label(d):
    if d is None:
        return "Date TBA"
    today=date.today()
    n=(d-today).days

    if n==0:
        return "today"
    elif n>0:
        return f"In {n} days"
    elif n==-1:
        return f"ended yesterday"
    else:
        return f"ended {-n} days ago"
    