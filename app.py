import calendar,datetime as dt,re,secrets,threading,time,uuid
from pathlib import Path
from typing import Literal
from fastapi import FastAPI,HTTPException,Header,Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field

app=FastAPI(title='Relay Candidate Intake · Synthetic Contract Fixture',version='0.1.0')
FIELDS=('name_token','birth_ym','area_text','job_type','has_ebike','start_text','experience_text')
OPTIONS={
 'name_token':['Sample Rider 007','Sample Rider 014'],
 'area_text':['North Harbor','Maple District','West Junction'],
 'job_type':['fulltime','parttime','undecided'],
 'has_ebike':['Yes','No'],
 'start_text':['Within 7 days','Within 30 days','Not sure'],
 'experience_text':['No previous experience','Less than a year','One year or more']}
POLICIES={'equipment':{'question':'Do I need a vehicle?','text':'This demo accepts applications with or without an e-bike. Ask the station about equipment before attending.','source':'Synthetic eligibility guide','version':'v1.2'},'documents':{'question':'What should I bring?','text':'Bring your booking reference. This sample does not request ID documents, bank details or photos.','source':'Synthetic interview checklist','version':'v1.0'}}
VERSION='intake-demo-v1'
store={};lock=threading.RLock()
IDS=[str(uuid.uuid5(uuid.NAMESPACE_DNS,'relay-candidate-fixture-'+str(i))) for i in range(2)]
def stations():
 now=dt.datetime.now(dt.timezone.utc)
 return [dict(id=IDS[i],name=n,lat=31+i*.07,lng=121+i*.05,distance_km=1.4+2.2*i,open_quota=5-i,slots=[(now+dt.timedelta(days=j)).replace(hour=10+i*2,minute=0,second=0,microsecond=0).isoformat() for j in [1,2,3]],arrival='Use the front entrance and quote your booking reference.',virtual_phone='+12025550104') for i,n in enumerate(['Harbor Station','Maple Station'])]
def fail(status,code,msg):raise HTTPException(status,{'code':code,'message':msg})
@app.exception_handler(HTTPException)
async def error(req,e):return JSONResponse(e.detail,status_code=e.status_code)
@app.exception_handler(RequestValidationError)
async def invalid(req,e):return JSONResponse({'code':'invalid_fields','message':'Check the highlighted field and try again.'},status_code=422)
class Open(BaseModel):
 source_channel:str=Field(default='direct',pattern=r'^[a-zA-Z0-9_-]{1,38}$')
class Consent(BaseModel):
 agree:bool
 version:Literal['intake-demo-v1']
class Message(BaseModel):
 text:str=Field(min_length=1,max_length=120)
class FieldEdit(BaseModel):
 field:Literal[*FIELDS]
 value:str=Field(min_length=1,max_length=120)
class Book(BaseModel):
 station_id:uuid.UUID
 slot_start:dt.datetime
def now():return dt.datetime.now(dt.timezone.utc)
def auth(authorization:str|None=Header(default=None)):
 if not authorization or not authorization.startswith('Bearer '):fail(401,'session_required','Start or resume an application.')
 token=authorization[7:]
 with lock:
  s=store.get(token)
  if not s or now()-dt.datetime.fromisoformat(s['created_at'])>dt.timedelta(hours=24):fail(401,'session_expired','This demo session has expired.')
  return token,s
def consented(auth):
 token,s=auth
 if not s['consent']:fail(403,'consent_required','Consent is required before registration.')
 if s['status'] in ('minor','handoff'):fail(409,'registration_ended','Registration has stopped.')
 return s
def progress(s):return dict(done=len(s['fields']),total=7,fields=[f for f in FIELDS if f in s['fields']])
def validated(f,v):
 v=v.strip()
 if f=='birth_ym':
  if not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',v):fail(422,'birth_month_format','Enter year and month, e.g. 1995-06.')
  y,m=map(int,v.split('-')); ref=now().date()
  if not 1900<=y<=ref.year or (y,m)>(ref.year,ref.month):fail(422,'birth_month_range','Enter a valid date in the past.')
  last=dt.date(y,m,calendar.monthrange(y,m)[1]); aged=ref.year-last.year-((ref.month,ref.day)<(last.month,last.day))
  return v,aged
 opts=OPTIONS[f]
 match=next((x for x in opts if x.lower()==v.lower()),None)
 if not match:fail(422,'fixture_value','Use one of the synthetic demo choices. Do not enter private details.')
 if f=='name_token':return 'fixture-name-'+match.rsplit(' ',1)[1],None
 return (match=='Yes' if f=='has_ebike' else match),None
def set_field(s,f,v):
 v,age=validated(f,v)
 if age is not None and age<18:
  # Keep no application data when eligibility cannot be verified using only a birth month.
  s['fields'].clear();s['booking']=None;s['status']='minor';return False
 s['fields'][f]=v
 return True
def public(s):
 return {k:s[k] for k in ['session_id','source_channel','consent','status','fields','booking']}|{'progress':progress(s)}
def view(s,reply='',actions=None,policy=None):
 f=next((x for x in FIELDS if x not in s['fields']),None)
 return {'reply':reply,'quick_replies':OPTIONS.get(f,[]),'progress':progress(s),'actions':actions or [],'policy':policy}
base='/api/v1'
@app.get('/health')
def health():return {'status':'ok'}
@app.post(base+'/agent/sessions',status_code=201)
def open_session(body:Open):
 with lock:
  for t,s in list(store.items()):
   if now()-dt.datetime.fromisoformat(s['created_at'])>dt.timedelta(hours=24):store.pop(t,None)
  if len(store)>=1000:fail(503,'fixture_capacity','Synthetic demo capacity reached.')
  token=secrets.token_urlsafe(32);sid=str(uuid.uuid4())
  store[token]={'session_id':sid,'source_channel':body.source_channel,'consent':None,'created_at':now().isoformat(),'status':'new','fields':{},'booking':None}
 return {'session_id':sid,'session_token':token}
@app.get(base+'/agent/sessions/{sid}')
def resume(sid:uuid.UUID,a=Depends(auth)):
 with lock:
  if str(sid)!=a[1]['session_id']:fail(404,'session_mismatch','Application not found.')
  return public(a[1])
@app.post(base+'/rights/consent')
def consent(b:Consent,a=Depends(auth)):
 if not b.agree:fail(403,'consent_declined','No application was submitted.')
 with lock:
  s=a[1]
  if not s['consent']:
   stamp=now();s['consent']={'consent_version':VERSION,'consent_at':stamp.isoformat(),'retention_until':(stamp+dt.timedelta(hours=24)).isoformat()};s['status']='collecting'
  return public(s)
@app.post(base+'/agent/sessions/{sid}/messages')
def message(sid:uuid.UUID,b:Message,a=Depends(auth)):
 with lock:
  s=consented(a)
  if str(sid)!=s['session_id']:fail(404,'session_mismatch','Application not found.')
  if b.text=='HANDOFF':s['status']='handoff';return view(s,'Use the human support option for the next step.',['handoff'])
  if b.text.startswith('POLICY:'):
   p=POLICIES.get(b.text[7:])
   if not p:return view(s,'No verified policy was found. Please contact a person.',['handoff'])
   return view(s,p['text'],policy=p)
  field=next((x for x in FIELDS if x not in s['fields']),None)
  if not field:return view(s,'Your application is ready.',['show_stations'])
  if not set_field(s,field,b.text):return view(s,'We cannot continue this application.',['end_minor'])
  if len(s['fields'])==7:s['status']='complete';return view(s,'Registration complete.',['show_stations'])
  return view(s,'Saved. Continue to the next question.')
@app.get(base+'/stations')
def get_stations(a=Depends(auth)):
 with lock:consented(a);return stations()
@app.post(base+'/bookings',status_code=201)
def book(b:Book,a=Depends(auth)):
 with lock:
  s=consented(a)
  if len(s['fields'])!=7:fail(409,'profile_incomplete','Finish all seven questions first.')
  site=next((x for x in stations() if x['id']==str(b.station_id) and b.slot_start.isoformat() in x['slots']),None)
  if not site:fail(422,'slot_unavailable','Select an available fixture slot.')
  if s['booking'] and s['booking']['status']=='booked':fail(409,'exists','Reschedule or cancel your existing booking.')
  s['booking']={'id':str(uuid.uuid4()),'candidate_id':s['session_id'],'station_id':site['id'],'station':site,'slot_start':b.slot_start.isoformat(),'status':'booked'}
  s['status']='booked'
  return s['booking']
def owned(bid,s):
 b=s['booking']
 if not b or b['id']!=str(bid) or b['status']!='booked':fail(404,'booking_not_found','No active booking found.')
 return b
@app.patch(base+'/bookings/{bid}')
def move(bid:uuid.UUID,b:Book,a=Depends(auth)):
 with lock:
  s=consented(a);old=owned(bid,s)
  site=next((x for x in stations() if x['id']==str(b.station_id) and b.slot_start.isoformat() in x['slots']),None)
  if not site:fail(422,'slot_unavailable','Select an available fixture slot.')
  s['booking']={**old,'station_id':site['id'],'station':site,'slot_start':b.slot_start.isoformat()}
  return s['booking']
@app.delete(base+'/bookings/{bid}')
def cancel(bid:uuid.UUID,a=Depends(auth)):
 with lock:
  s=consented(a);b=owned(bid,s);b['status']='cancelled';s['status']='complete';return b
@app.get(base+'/rights/profile')
def profile(a=Depends(auth)):
 with lock:return public(a[1])
@app.patch(base+'/rights/profile')
def correct(body:FieldEdit,a=Depends(auth)):
 with lock:
  s=consented(a)
  if body.field not in s['fields']:fail(409,'not_collected','Answer this question in registration first.')
  set_field(s,body.field,body.value);return public(s)
@app.get(base+'/rights/export')
def download(a=Depends(auth)):
 with lock:return JSONResponse(public(a[1]),headers={'Content-Disposition':'attachment; filename="relay-data-copy.json"','Cache-Control':'no-store'})
@app.delete(base+'/rights/consent')
def revoke(a=Depends(auth)):
 with lock:
  store.pop(a[0],None)
  return {'deleted':True,'session_revoked':True}
if (Path(__file__).parent/'dist').is_dir():app.mount('/',StaticFiles(directory=Path(__file__).parent/'dist',html=True),name='candidate-h5')
