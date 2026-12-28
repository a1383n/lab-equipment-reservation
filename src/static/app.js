const $ = selector => document.querySelector(selector);
const user = $('#user');
const device = $('#equipment');
const day = $('#day');
const list = $('#history');
const modal = $('dialog');
const names = new Map();
const errors = {
  time_conflict: 'این دستگاه در بازهٔ انتخابی رزرو شده است. زمان دیگری انتخاب کنید.',
  reservation_already_started: 'نوبت شروع شده و امکان لغو وجود ندارد.',
  invalid_interval: 'زمان شروع باید در آینده و پیش از پایان باشد.',
  reservation_not_found: 'این نوبت در حساب شما پیدا نشد.',
  database_busy: 'پایگاه داده مشغول است. دوباره تلاش کنید.'
};
const dateLabel = d => d.toLocaleDateString('fa-IR', {dateStyle:'full'});
const timeLabel = d => d.toLocaleTimeString('fa-IR', {hour:'2-digit',minute:'2-digit',hour12:false});
function localDay(d) {
  return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,10);
}
const tomorrow = new Date();
tomorrow.setDate(tomorrow.getDate()+1);
day.min = localDay(new Date());
day.value = localDay(tomorrow);
day.oninput = () => {
  $('#persian').textContent = day.value ? dateLabel(new Date(day.value+'T12:00')) : '';
};
day.oninput();
$('#today').textContent = dateLabel(new Date());
$('#zone').textContent = 'زمان محلی دستگاه شما · '+Intl.DateTimeFormat().resolvedOptions().timeZone;

async function api(url, data) {
  const headers = {Authorization:'Bearer student-'+user.value+'-demo'};
  const options = {headers,cache:'no-store'};
  if (data) {
    headers['Content-Type']='application/json';
    options.method='POST';
    options.body=JSON.stringify(data);
  }
  const response = await fetch(url,options);
  const result = await response.json();
  if (!response.ok) throw new Error(errors[result.error] || 'درخواست انجام نشد. دوباره تلاش کنید.');
  return result;
}

function notify(text, error=false) {
  $('#message').textContent=text;
  $('#message').classList.toggle('error',error);
}

function showBooking(item) {
  const start = new Date(item.starts_at);
  const end = new Date(item.ends_at);
  const cancelled = item.status==='cancelled';
  const title = names.get(item.equipment_id) || 'دستگاه '+item.equipment_id;
  const period = dateLabel(start)+'، '+timeLabel(start)+' تا '+
    (localDay(start)===localDay(end)?'':dateLabel(end)+'، ')+timeLabel(end);
  const card = document.createElement('article');
  card.innerHTML='<div class="row"><b></b><span></span></div><p></p>';
  card.querySelector('b').textContent=title;
  card.querySelector('p').textContent=period;
  const badge=card.querySelector('span');
  badge.textContent=cancelled?'لغوشده':'تأییدشده';
  if(cancelled) badge.className='old';
  if(!cancelled && start>Date.now()) {
    const button=document.createElement('button');
    button.className='danger';
    button.textContent='لغو رزرو';
    button.onclick=()=>{
      $('#details').textContent=title+'، '+period;
      $('#cancel').onclick=()=>{
        modal.close();
        run(async()=>{
          await api('/reservations/'+item.id+'/cancel',{});
          notify('نوبت لغو شد و زمان آن آزاد شد.');
        });
      };
      modal.showModal();
    };
    card.append(button);
  }
  list.append(card);
}
$('#back').onclick=()=>modal.close();

async function load() {
  if(!names.size) {
    const {equipment}=await api('/equipment');
    for(const item of equipment) {
      const title=({'Digital Oscilloscope':'اسیلوسکوپ دیجیتال','Soldering Station':'ایستگاه لحیم‌کاری'})[item.name] || item.name;
      names.set(item.id,title);
      device.add(new Option(title+' · '+item.id.toLocaleString('fa'),item.id));
    }
  }
  const {reservations}=await api('/reservations');
  list.replaceChildren();
  reservations.sort((a,b)=>b.id-a.id).forEach(showBooking);
  if(!reservations.length) list.innerHTML=`<div class="empty">
    <svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
      <rect x="3" y="6" width="26" height="23" rx="4"/><path d="M3 13h26M10 3v6M22 3v6M12 21h8M16 17v8"/>
    </svg><b>هنوز نوبتی ندارید</b>پس از ثبت رزرو، زمان و وضعیت نوبت را اینجا می‌بینید.</div>`;
}

async function run(action) {
  const controls=document.querySelectorAll('input,select,button');
  controls.forEach(c=>c.disabled=true);
  notify('');
  list.textContent='در حال دریافت نوبت‌ها…';
  try {
    if(action) await action();
  } catch(e) {
    notify(e instanceof TypeError?'ارتباط با سرور برقرار نشد.':e.message,true);
  }
  try {
    await load();
  } catch {
    list.textContent='دریافت اطلاعات ممکن نشد. اتصال به سرور را بررسی و به‌روزرسانی کنید.';
  } finally {
    controls.forEach(c=>c.disabled=false);
    $('#submit').disabled=!names.size;
  }
}
$('form').onsubmit=e=>{
  e.preventDefault();
  const start=new Date(day.value+'T'+$('#start').value);
  const end=new Date(day.value+'T'+$('#end').value);
  if(!(end>start && start>Date.now())) return notify(errors.invalid_interval,true);
  const payload={equipment_id:Number(device.value),starts_at:start.toISOString(),ends_at:end.toISOString()};
  run(async()=>{
    await api('/reservations',payload);
    notify('رزرو شما تأیید شد.');
  });
};
user.onchange=$('#refresh').onclick=()=>run();
run();
