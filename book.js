(function(){
var H=3600000,D=86400000,OFF=3*H,DN=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'],MN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
var days=document.getElementById('days'),slots=document.getElementById('slots'),go=document.getElementById('go'),day=null,slot=null;
function p(n){return (n<10?'0':'')+n}
function t12(h,m){return ((h+11)%12+1)+':'+p(m)+(h<12?' am':' pm')}
function pick(box,b){[].forEach.call(box.children,function(x){x.setAttribute('aria-pressed',x===b)})}
function filled(){return ['bn','bo','be','bt'].every(function(id){return document.getElementById(id).value.trim()})&&/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(document.getElementById('be').value.trim())}
function ready(){go.disabled=!(day&&slot&&filled())}
function showSlots(){
  slots.innerHTML='';slot=null;ready();
  var wd=new Date(Date.UTC(day.y,day.m,day.d)).getUTCDay(),from=wd<=4?36:16,to=wd<=4?44:40;
  for(var i=from;i<to;i++){
    var u=Date.UTC(day.y,day.m,day.d,0,i*30)-OFF;
    if(u<Date.now()+D)continue;
    var b=document.createElement('button');b.type='button';
    var loc=new Date(u).toLocaleTimeString([], {hour:'numeric',minute:'2-digit'});
    var loc2=new Date(u+1800000).toLocaleTimeString([], {hour:'numeric',minute:'2-digit'});
    b.innerHTML=loc+' – '+loc2;
    (function(b,u,i){b.addEventListener('click',function(){slot={u:u,i:i};pick(slots,b);ready()})})(b,u,i);
    slots.appendChild(b);
  }
  if(!slots.children.length)slots.innerHTML='<p class="small">No times left on this day. Please choose another day.</p>';
}
document.getElementById('tzn').textContent='Times are shown in your local time ('+(Intl.DateTimeFormat().resolvedOptions().timeZone||'your device time zone')+').';
var now=new Date(Date.now()+OFF);
for(var k=1;k<=21;k++){
  var r=new Date(Date.UTC(now.getUTCFullYear(),now.getUTCMonth(),now.getUTCDate()+k));
  var b=document.createElement('button');b.type='button';
  b.textContent=DN[r.getUTCDay()]+' '+r.getUTCDate()+' '+MN[r.getUTCMonth()];
  (function(b,r){b.addEventListener('click',function(){day={y:r.getUTCFullYear(),m:r.getUTCMonth(),d:r.getUTCDate(),label:b.textContent+' '+r.getUTCFullYear()};pick(days,b);showSlots()})})(b,r);
  days.appendChild(b);
}
['bn','bo','be','bt'].forEach(function(id){document.getElementById(id).addEventListener('input',ready)});
go.addEventListener('click',function(){
  var loc=new Date(slot.u).toLocaleString([], {weekday:'short',day:'numeric',month:'short',hour:'numeric',minute:'2-digit',timeZoneName:'short'});
  var e=encodeURIComponent,NL='\n';
  var body='Consultation request (30 minutes)'+NL+NL+'Day: '+day.label+NL+'Time: '+t12(Math.floor(slot.i/2),(slot.i%2)*30)+' Riyadh time (UTC+3)'+NL+'My local time: '+loc+NL+NL+'Name: '+document.getElementById('bn').value+NL+'Organisation: '+document.getElementById('bo').value+NL+'Email: '+document.getElementById('be').value+NL+NL+'Topic: '+document.getElementById('bt').value+NL;
  location.href='mailto:contact@maliconsults.com?subject='+e('Consultation request: '+day.label+', '+t12(Math.floor(slot.i/2),(slot.i%2)*30)+' Riyadh time')+'&body='+e(body);
  if(!filled()){document.getElementById('msg').textContent='Please fill in all four fields with a valid email address, and choose a day and a time.';return}
  document.getElementById('msg').textContent='Your email app should now be open with the request. Send that email to complete the request. The time is confirmed only when you receive a reply.';
});
})();
