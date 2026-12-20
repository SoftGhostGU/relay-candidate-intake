"""Repeatable HTTP contract checks against the synthetic localhost fixture."""
import json,urllib.request,urllib.error
BASE='http://127.0.0.1:8180'
def req(path,body=None,token=None,method=None):
 headers={'Content-Type':'application/json'} if body is not None else {}
 if token:headers['Authorization']='Bearer '+token
 r=urllib.request.Request(BASE+path,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method)
 try:
  with urllib.request.urlopen(r,timeout=4) as res:return res.status,json.load(res)
 except urllib.error.HTTPError as e:return e.code,json.load(e)
api='/api/v1'
n=0
def verify(name,cond):
 global n
 assert cond,name
 n+=1; print('PASS',name)
status,x=req(api+'/agent/sessions',{'source_channel':'poster_demo'},method='POST');sid=x['session_id'];token=x['session_token']
messages=f'{api}/agent/sessions/{sid}/messages'
verify('session contract and token',status==201 and len(token)>25)
code,err=req(messages,{'text':'Sample Rider 007'},token,'POST')
verify('no registration before consent',code==403 and set(err)=={'code','message'})
verify('decline has no consent receipt',req(api+'/rights/consent',{'agree':False,'version':'intake-demo-v1'},token,'POST')[0]==403)
code,record=req(api+'/rights/consent',{'agree':True,'version':'intake-demo-v1'},token,'POST')
verify('server consent receipt has channel, version, timestamp',record['source_channel']=='poster_demo' and record['consent']['consent_version']=='intake-demo-v1' and 'consent_at' in record['consent'])
for i,a in enumerate(['Sample Rider 007','1995-06','North Harbor','parttime','Yes','Within 7 days','Less than a year'],1):
 c,r=req(messages,{'text':a},token,'POST')
 verify(f'progress {i}/7',c==200 and r['progress']['done']==i and r['progress']['total']==7)
verify('contract recommends station after last answer',r['actions']==['show_stations'])
v=req(messages,{'text':'POLICY:equipment'},token,'POST')[1]
verify('policy answer cites source and version',v['policy']['source'] and v['policy']['version'])
verify('unknown policy returns handoff',req(messages,{'text':'POLICY:missing'},token,'POST')[1]['actions']==['handoff'])
code,sites=req(api+'/stations',token=token);verify('fixture stations and slots',code==200 and len(sites)==2 and len(sites[0]['slots'])==3)
code,b=req(api+'/bookings',{'station_id':sites[0]['id'],'slot_start':sites[0]['slots'][0]},token,'POST');verify('appointment confirmation',code==201 and b['status']=='booked')
path=api+'/bookings/'+b['id'];verify('reschedule to other station',req(path,{'station_id':sites[1]['id'],'slot_start':sites[1]['slots'][0]},token,'PATCH')[1]['station_id']==sites[1]['id'])
verify('cancel restores ready flow',req(path,token=token,method='DELETE')[1]['status']=='cancelled')
profile=api+'/rights/profile';verify('view saved data',req(profile,token=token)[1]['progress']['done']==7)
verify('correct a field',req(profile,{'field':'area_text','value':'West Junction'},token,'PATCH')[1]['fields']['area_text']=='West Junction')
verify('export matches saved data',req(api+'/rights/export',token=token)[1]['fields']['area_text']=='West Junction')
verify('revoke deletes session',req(api+'/rights/consent',token=token,method='DELETE')[1]['deleted'])
verify('old session no longer works',req(profile,token=token)[0]==401)
verify('schema exposes current message contract',messages.replace(sid,'{sid}') in req('/openapi.json')[1]['paths'])
print(n,'HTTP contract checks passed')
