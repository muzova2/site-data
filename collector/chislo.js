
/* Число дня: заготовки и выбор.
   На сайте это будет считать ежедневный скрипт и класть в маленький файл day.json;
   здесь для эскиза считается прямо в браузере из тех же данных site-data. */
(function(){
const B='https://bulkacapital.ru';
const n=(v,d=2)=>v.toLocaleString('ru-RU',{minimumFractionDigits:d,maximumFractionDigits:d});
const sg=(v,d=1)=>(v>0?'+':v<0?'−':'')+n(Math.abs(v),d);
const pl=(k,a,b,c)=>{k=Math.abs(k)%100;const r=k%10;return k>10&&k<20?c:r===1?a:r>=2&&r<=4?b:c};
const MN=['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'];
const dt=s=>{const d=new Date(s+'T12:00');return d.getDate()+' '+MN[d.getMonth()]};
const days=(a,b)=>Math.round((new Date(b+'T12:00')-new Date(a+'T12:00'))/864e5);
const addD=(s,k)=>{const d=new Date(s+'T12:00');d.setDate(d.getDate()+k);return d.toISOString().slice(0,10)};

/* D = {curve, indices, fx, shares, dividends, coupons, dohod} */
window.numberCandidates=function(D){
  const C=D.curve,I=D.indices,F=D.fx,S=D.shares,today=C.updated,tm=new Date(Date.now()+108e5).toISOString().slice(0,10);
  const ix=Object.fromEntries(I.rows.map(r=>[r[0],r])),fx=Object.fromEntries(F.items.map(r=>[r.id,r]));
  const T=C.tenors,now=C.curves[0].vals,i1=T.indexOf(1),i10=T.indexOf(10),key=C.key.at(-1)[1],keyD=C.key.at(-1)[0];
  const m1c=C.curves.find(c=>c.k==='m1').vals,sp=now[i10]-now[i1],spM=m1c[i10]-m1c[i1];
  const ds=D.dohod.series,ser=id=>ds.find(s=>s.id===id).r[String(D.dohod.last)];
  const f=S.fields,c=k=>f.indexOf(k),PE=c('pe'),RO=c('roe'),CP=c('cap'),DY=c('dy'),D1=c('d1'),NM=c('name');
  const out=[];const add=o=>{if(o&&o.big!=null)out.push(o)};
  const sec=I.rows.filter(r=>r[2]==='Акции: отрасли');

  /* ставки и облигации */
  const sinceKey=days(keyD,today);
  add({id:'key',grp:'Ставки',big:n(key,key%1?2:0)+'%',cap:`ключевая ставка Банка России, действует с ${dt(keyD)}`,href:'/klyuchevaya-stavka',
    score:sinceKey<=3?9:1.5,why:sinceKey<=3?'ставку только что изменили':'спокойный день: ставка не менялась'});
  if(D.cpi&&D.cpi.core_saar3!=null){const cs=D.cpi.core_saar3;
    add({id:'real',grp:'Ставки',big:n(key-cs,1)+'%',cap:`реальная ставка: ключевая ${n(key,key%1?2:0)}% минус базовая инфляция без сезонности в среднем за 3 месяца (${n(cs,1)}%)`,href:'/klyuchevaya-stavka',
      score:1.2,why:'спокойная заготовка'})}
  if(D.cpi&&D.cpi.saar3!=null){const P=D.cpi,MNN=['январь','февраль','март','апрель','май','июнь','июль','август','сентябрь','октябрь','ноябрь','декабрь'],m=MNN[+P.month.slice(5)-1],r3=MNN[(+P.month.slice(5)+9)%12]+'–'+m,
      d1=P.saar-P.saar_prev,d2=P.core_saar-P.core_saar_prev,fr=!!P.month_date&&days(P.month_date,tm)<=3;
    add({id:'saar',grp:'Инфляция',big:n(P.saar3,1)+'%',cap:`инфляция без сезонности в среднем за ${r3}, в пересчёте на год (SAAR)`,href:'/inflyaciya-po-godam',
      score:fr?1.2+Math.abs(d1)/1.5*2:1.2,why:'выше, когда инфляция заметно сдвинулась за месяц'});
    add({id:'coresaar',grp:'Инфляция',big:n(P.core_saar3,1)+'%',cap:`базовая инфляция без сезонности в среднем за ${r3}, в пересчёте на год: её Банк России смотрит при решении по ставке`,href:'/inflyaciya-po-godam',
      score:fr?1.2+Math.abs(d2)/0.8*2:1.2,why:'выше, когда базовая инфляция заметно сдвинулась за месяц'})}
  const hw=k=>{const h=C.hist[k].filter(v=>typeof v==='number');return h.at(-1)-h.at(-2)};
  const w1=hw('y1'),w10=hw('y10');
  add({id:'ofz1',grp:'Ставки',big:n(now[i1])+'%',cap:`дают ОФЗ на 1 год, за неделю ${sg(w1,2)} п.п.`,href:'/krivaya-ofz',score:1.1+Math.abs(w1)/0.15*2,why:'выше, когда доходность сильно сдвинулась за неделю'});
  add({id:'ofz10',grp:'Ставки',big:n(now[i10])+'%',cap:`дают ОФЗ на 10 лет, за неделю ${sg(w10,2)} п.п.`,href:'/krivaya-ofz',score:1.1+Math.abs(w10)/0.15*2,why:'выше, когда доходность сильно сдвинулась за неделю'});
  const ofzAbove=C.bonds.filter(b=>b[2]>key).length;
  add({id:'ofzkey',grp:'Облигации',big:`${ofzAbove} из ${C.bonds.length}`,cap:'выпусков ОФЗ дают доходность выше ключевой ставки',href:'/skriner-obligaciy',score:1,why:'спокойная заготовка'});

  /* акции */
  const im=ix.IMOEX;
  if(im)add({id:'imoexday',grp:'Акции',big:sg(im[6])+'%',cap:`индекс Мосбиржи за день, ${n(im[5])} пунктов`,href:'/indeksy-mosbirzhi',score:Math.abs(im[6])/1*3,why:'чем сильнее движение рынка за день, тем выше'});
  if(im)add({id:'imoexhi',grp:'Акции',big:sg(im[15])+'%',cap:`индекс Мосбиржи ниже максимума за год (${n(im[22],0)} пунктов)`,href:'/indeksy-mosbirzhi',score:1.2+(im[15]<-15?1:0),why:'выше при глубокой просадке'});
  const neg=sec.filter(r=>r[11]<0).length;
  add({id:'sectors',grp:'Акции',big:`${neg} из ${sec.length}`,cap:'отраслей в минусе с начала года',href:'/indeksy-mosbirzhi',score:1+(neg===sec.length||neg===0?1:0),why:'выше, когда рынок движется весь в одну сторону'});
  const bs=sec.slice().sort((a,b)=>Math.abs(b[6])-Math.abs(a[6]))[0];
  add({id:'sectorday',grp:'Акции',big:sg(bs[6])+'%',cap:`за день ${bs[6]<0?'упал':'вырос'} отраслевой индекс «${bs[1]}», сильнее всех отраслей`,href:'/indeksy-mosbirzhi',score:Math.abs(bs[6])/1.5*2.5,why:'чем сильнее движение отрасли, тем выше'});
  const big=S.rows.filter(r=>r[CP]>0).sort((a,b)=>b[CP]-a[CP]).slice(0,40),mv=big.slice().sort((a,b)=>Math.abs(b[D1])-Math.abs(a[D1]))[0];
  add({id:'mover',grp:'Акции',big:sg(mv[D1])+'%',cap:`${mv[NM]} за день: самое сильное движение среди 40 крупнейших компаний`,href:'/analiz-akciy',score:Math.abs(mv[D1])/4*3,why:'чем сильнее движение, тем выше'});
  const fut=[];D.dividends.companies.forEach(co=>co.pays.forEach(p=>{const d=p[3]||p[0];if(d>=tm)fut.push([d,co,p])}));fut.sort((a,b)=>a[0]<b[0]?-1:1);
  if(fut.length){const [d,co,p]=fut[0],k=days(tm,d),y=co.price?p[1]/co.price*100:null;
    add({id:'cutoff',grp:'Дивиденды',big:n(p[1],p[1]%1?2:0)+' ₽',cap:`дивиденд ${co.name}${y?`, ${n(y,1)}% от цены`:''}: ${k?`купить нужно до ${dt(d)}, через ${k} ${pl(k,'день','дня','дней')}`:`купить нужно до ${dt(d)}, сегодня последний день`}`,href:'/kalendar-dividendov',
      score:k===0?10:0.3,why:'только в последний день покупки'})}
  const rv=ix.RVI;if(rv)add({id:'rvi',grp:'Акции',big:n(rv[5],1),cap:'индекс страха RVI: чем выше, тем сильнее рынок ждёт резких движений',href:'/indeksy-mosbirzhi',score:(rv[5]>40?6:0)+Math.abs(rv[6])/8*3,why:'выше, когда страх растёт'});

  /* валюта, золото, итоги года */
  const u=fx.USD;if(u)add({id:'usd',grp:'Валюта',big:n(u.price)+' ₽',cap:`курс доллара Банка России, за день ${sg(u.d1)}%`,href:'/kursy-valyut',score:0.5+Math.abs(u.d1)/0.8*3,why:'чем сильнее движение рубля, тем выше'});
  const y=fx.CNY;if(y)add({id:'cny',grp:'Валюта',big:sg(y.ytd)+'%',cap:`юань с начала года, сейчас ${n(y.price)} ₽`,href:'/kursy-valyut',score:0.9,why:'спокойная заготовка'});
  const g=fx.AU;if(g)add({id:'gold',grp:'Золото',big:n(g.price,0)+' ₽',cap:`за грамм золота, за день ${sg(g.d1)}%`,href:'/kursy-valyut',score:Math.abs(g.d1)/1.2*2.5,why:'чем сильнее движение золота, тем выше'});
  const bt=fx.MOEXBTC;if(bt)add({id:'btc',grp:'Валюта',big:sg(bt.d1)+'%',cap:`биткоин за день, ${n(bt.price,0)} $`,href:'/kursy-valyut',score:Math.abs(bt.d1)/3*2,why:'чем сильнее движение, тем выше'});
  if(D.futures){const FU=D.futures,ff=k=>FU.fields.indexOf(k),br=FU.rows.find(r=>r[ff('asset')]==='BR'&&r[ff('near')]==='ближайший');
    if(br)add({id:'oil',grp:'Нефть',big:n(br[ff('price')])+' $',cap:`баррель нефти Brent (ближайший фьючерс на Мосбирже), за день ${sg(br[ff('d1')])}%`,href:'/fyuchersy',score:0.5+Math.abs(br[ff('d1')])/2*3,why:'чем сильнее движение нефти, тем выше'})}
  add({id:'depstocks',grp:'Итоги года',big:sg(ser('dep'))+'%',cap:`принесли вклады с начала года, акции с дивидендами ${sg(ser('mcftr'))}%`,href:'/dohodnost-aktivov',score:1,why:'спокойная заготовка'});
  return out;
};

/* выбор: самое заметное за день, но не та же заготовка, что вчера */
window.pickNumber=function(list,prevId){
  const s=list.slice().sort((a,b)=>b.score-a.score);
  return s.find(o=>o.id!==prevId)||s[0];
};
/* 18.12.2026: память «Числа дня». Число, показанное в один из 7 прошлых дней, не выбирается
   (инфляция saar и coresaar — одна тема). Историю ведёт GitHub в data/chislo.json; выбранное
   на сегодня держится весь день, цифры в нём обновляются. */
const TOPIC={saar:'infl',coresaar:'infl'},GAP=7;
window.numberTopic=id=>TOPIC[id]||id;
window.pickNumberDay=function(list,CH){
  const tm=new Date(Date.now()+108e5).toISOString().slice(0,10),s=list.slice().sort((a,b)=>b.score-a.score);
  const H=(CH&&CH.history)||[],t=H.find(h=>h.date===tm);
  if(t){const o=s.find(x=>x.id===t.id);if(o)return o;if(t.big)return t}
  const ban=new Set(H.filter(h=>h.date<tm&&days(h.date,tm)<=GAP).map(h=>numberTopic(h.id)));
  return s.find(o=>!ban.has(numberTopic(o.id)))||s[0];
};
window.NUMBER_B=B;
})();

