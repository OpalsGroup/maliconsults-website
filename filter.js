(function(){
var f=document.getElementById('filter');if(!f)return;f.hidden=false;
var b=f.querySelectorAll('button'),li=document.querySelectorAll('.posts li');
f.addEventListener('click',function(e){var t=e.target;if(t.tagName!=='BUTTON')return;var s=t.getAttribute('data-s');
for(var i=0;i<b.length;i++)b[i].className=b[i]===t?'on':'';
for(var j=0;j<li.length;j++)li[j].style.display=(!s||li[j].classList.contains(s))?'':'none';});
})();
