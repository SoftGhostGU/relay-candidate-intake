import assert from 'node:assert/strict';
import {chromium} from 'playwright';
import {mkdirSync} from 'node:fs';
const host=process.env.H5_URL||'http://127.0.0.1:8180';
const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_BIN?{executablePath:process.env.CHROMIUM_BIN}:{})});
const evidence=process.env.EVIDENCE_DIR||'evidence';
mkdirSync(evidence,{recursive:true});
const answers=['Sample Rider 007','1995-06','North Harbor','Part-time','Yes','Within 7 days','Less than a year'];
let count=0;
function ok(name){count++;console.log('PASS',name)}
async function visible(page,label){
 const target=page.getByRole('heading',{name:label,exact:true});
 await target.waitFor();
 assert(await page.getByText('This service is provided by AI.',{exact:false}).isVisible());
}
async function enter(page){await page.goto(host+'/?source_channel=poster_north');await visible(page,'Apply to ride');await page.getByRole('checkbox').check();await page.getByRole('button',{name:'Agree and start'}).click();await visible(page,'What name should we use?')}
try {
 const context=await browser.newContext({viewport:{width:390,height:844},acceptDownloads:true});
 const p=await context.newPage(),err=[];
 p.on('pageerror',e=>err.push(e.message));
 await p.goto(host+'/?source_channel=poster_north');await visible(p,'Apply to ride');
 assert(!(await p.getByRole('button',{name:'Agree and start'}).isEnabled()));
 await p.getByRole('button',{name:'Decline consent'}).click();
 await visible(p,'No application started');
 assert.equal(await p.getByRole('link',{name:'Call demo support'}).getAttribute('href'),'tel:+12025550104');
 assert(await p.evaluate(()=>localStorage.length===0));ok('Consent gate, working decline route and no session created');
 await enter(p);
 let fixture=await p.evaluate(()=>JSON.parse(localStorage.getItem('relay-application-session')));
 let api=await p.request.get(host+'/api/v1/agent/sessions/'+fixture.session_id,{headers:{Authorization:'Bearer '+fixture.session_token}});
 let data=await api.json();assert.equal(data.source_channel,'poster_north');assert.equal(data.consent.consent_version,'intake-demo-v1');assert(!Number.isNaN(Date.parse(data.consent.consent_at)));ok('Channel and consent receipt');
 await p.getByRole('button',{name:answers[0],exact:true}).click();
 await visible(p,'What is your birth month?');
 await p.getByLabel('Birth month (YYYY-MM)').fill('1995-06');await p.getByRole('button',{name:'Send answer'}).click();
 await visible(p,'Where would you like to work?');
 await context.setOffline(true);await p.getByText('Offline. Reconnect to continue.',{exact:false}).waitFor();
 await new Promise(r=>setTimeout(r,10000));await context.setOffline(false);
 await visible(p,'Where would you like to work?');assert.equal(await p.locator('progress').getAttribute('value'),'2');
 await p.reload();await visible(p,'Where would you like to work?');ok('10-second disconnect, reconnect and full reload preserve 2/7');
 for(const [i,a] of answers.slice(2).entries()){
  await p.getByRole('button',{name:a,exact:true}).first().click();
  if(i<4)await p.getByRole('progressbar').waitFor().then(()=>p.waitForFunction(n=>Number(document.querySelector('progress')?.value)===n,i+3))
 }
 await visible(p,'Ready for an interview?');
 await p.getByRole('button',{name:'Do I need a vehicle?'}).click();
 await p.getByText('Source: Synthetic eligibility guide',{exact:false}).waitFor();ok('All seven questions and versioned policy card');
 await p.getByRole('button',{name:'Find a station'}).click();await visible(p,'Choose a station');
 await p.getByRole('radio').first().check();await p.getByRole('button',{name:'Confirm interview'}).click();await visible(p,'Interview booked');
 await p.getByRole('button',{name:'Reschedule'}).click();await visible(p,'Reschedule interview');
 await p.getByRole('radio').nth(3).check();await p.getByRole('button',{name:'Confirm interview'}).click();await visible(p,'Interview booked');
 await p.getByRole('heading',{name:'Maple Station'}).waitFor();
 await p.getByRole('button',{name:'Cancel booking'}).click();await visible(p,'Ready for an interview?');ok('Station slot → booking → reschedule → cancellation');
 await p.getByRole('button',{name:'My data'}).click();await visible(p,'My application data');
 let area=p.locator('.info').filter({hasText:'Preferred area'});await area.getByRole('button',{name:'Correct'}).click();await p.getByLabel('New preferred area').selectOption('West Junction');await p.getByRole('button',{name:'Save correction'}).click();await area.getByText('West Junction').waitFor();
 const downloaded=p.waitForEvent('download');await p.getByRole('button',{name:'Download data copy'}).click();assert.equal((await downloaded).suggestedFilename(),'relay-data-copy.json');
 await p.getByRole('button',{name:'Revoke consent and delete'}).click();await p.getByRole('button',{name:'Confirm deletion'}).click();await visible(p,'Your data was deleted');assert(await p.evaluate(()=>localStorage.length===0));
 const revoked=await p.request.get(host+'/api/v1/rights/profile',{headers:{Authorization:'Bearer '+fixture.session_token}});assert.equal(revoked.status(),401);
 ok('Read, correct, download, revoke and server token invalidation');
 assert.deepEqual(err,[]);await context.close();
 const handoff=await browser.newPage();await enter(handoff);await handoff.getByRole('button',{name:'Switch to a human'}).click();await visible(handoff,'Talk to a person');await handoff.getByRole('button',{name:'Request demo handoff'}).click();await handoff.getByText('Demo handoff recorded.',{exact:false}).waitFor();await handoff.close();ok('Human handoff available after consent with fixture receipt');
 const minor=await browser.newPage();await enter(minor);await minor.getByRole('button',{name:answers[0],exact:true}).click();await minor.getByLabel('Birth month (YYYY-MM)').fill('2018-07');await minor.getByRole('button',{name:'Send answer'}).click();await visible(minor,'We can’t continue this application');assert.equal(await minor.getByRole('button',{name:'Send answer'}).count(),0);await minor.close();ok('Minor guard stops collection');
 for(const width of [375,390,414]){
  const m=await browser.newPage({viewport:{width,height:844}});
  await enter(m);
  for(const size of [100,150]){
   if(size===150)await m.addStyleTag({content:'html{font-size:150%!important}'});
   const dims=await m.evaluate(()=>({w:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
   assert.equal(dims.w,dims.scroll,JSON.stringify({width,size,dims}));
   await m.screenshot({path:evidence+'/candidate-'+width+'-'+size+'.png',fullPage:true});
  }
  await m.close();ok('Responsive '+width+'px at default and 150% root font scale');
 }
 console.log(count+' scenarios passed; synthetic test only');
} finally {await browser.close()}
