import type{Product,Lang,Catalogue}from'./types';
export const safeId=(id:string)=>id.replace(/[^A-Za-z0-9_-]/g,'').slice(0,120);
export const isValidProductId=(id:string)=>/^[A-Za-z0-9_-]{1,120}$/.test(id);
export const productShareUrl=(id:string,base:string)=>isValidProductId(id)?`${base.split(/[?#]/)[0]}?product=${encodeURIComponent(id)}`:base.split(/[?#]/)[0];
export const orderUrl=(p:Product,src='src_web_v2')=>`https://t.me/kings_shop_helper_bot?start=product_${safeId(p.id)}_${src}`;
export const normalize=(s:string)=>s.toLowerCase().normalize('NFKD').replace(/[\u064B-\u065F\u0670]/g,'').replace(/[إأآ]/g,'ا').replace(/ة/g,'ه').replace(/ى/g,'ي').replace(/ؤ/g,'و').replace(/ئ/g,'ي').replace(/[^a-z0-9\u0600-\u06FF]+/g,' ').trim();
const aliases:Record<string,string>={'شات جي بي تي':'chatgpt','شاتجى بى تى':'chatgpt','تشات جي بي تي':'chatgpt','شات جيبتي':'chatgpt','جي بي تي':'gpt chatgpt','كلود':'claude','جيميناي':'gemini','جيميني':'gemini','جيميناى':'gemini','جوجل':'google','ميشي':'meshy','ميشى':'meshy','كانفا':'canva','كاب كات':'capcut','كابكت':'capcut','ستيم':'steam','بلايستيشن':'playstation|psn|ps','بلاي ستيشن':'playstation|psn|ps','اكس بوكس':'xbox','إكس بوكس':'xbox','في بي ان':'vpn','فيزا':'visa','ديسكورد':'discord','نترو':'nitro','سبوتيفاي':'spotify','يوتيوب':'youtube','دولينجو':'duolingo','كورسيرا':'coursera','ادوبي':'adobe','أدوبي':'adobe','فوتوشوب':'photoshop adobe','اليستريتور':'illustrator adobe','مايكروسوفت':'microsoft','اوفيس':'office microsoft','ويندوز':'windows microsoft','نورد':'nordvpn nord','اكسبريس':'expressvpn express','سيرفشارك':'surfshark','بروتون':'proton','كاسبرسكي':'kaspersky','افاست':'avast','بيت ديفيندر':'bitdefender','اليفن لابز':'elevenlabs','هيجن':'heygen','رنواي':'runway','ميدجيرني':'midjourney','بيربلكسيتي':'perplexity','كيرسر':'cursor','نوشن':'notion','فيجما':'figma','شريحة':'esim','اي سيم':'esim','بطاقة هدية':'gift card|giftcard','بطاقة':'card|gift','كارت هدية':'gift card|giftcard','كارت':'card|gift','هدية':'gift','العاب':'games game','لعبة':'game','ذكاء اصطناعي':'ai','اشتراك':'subscription','حساب':'account','ضمان':'warranty','مصر':'egypt eg','اليابان':'japan','امريكي':'us usa united states','أمريكي':'us usa united states','سعودي':'saudi','تركي':'turkey turkish','شهر':'month monthly 1m','سنة':'year yearly 1y 12m','دائم':'permanent lifetime perpetual','كود':'code key','مفتاح':'key code','رصيد':'balance credit credits','نجوم':'stars','جواهر':'gems','عملات':'coins','نقاط':'points'};
export function searchText(p:Product){return normalize(`${p.id.replace(/-/g,' ')} ${p.name_ar} ${p.name_en} ${p.category} ${p.summary_ar} ${p.summary_en||''} ${p.duration} ${p.account_type} ${p.warranty}`)}
function queryGroups(raw:string){
 let q=normalize(raw.slice(0,80));const groups:string[][]=[];
 // Replace the longest spoken-Arabic phrases first. Each alias is an OR
 // group, while separate words in the query remain AND conditions. The old
 // implementation required both the Arabic words and their English alias,
 // so natural searches such as «شات جي بي تي» returned no results.
 for(const[k,v]of Object.entries(aliases).sort((a,b)=>normalize(b[0]).length-normalize(a[0]).length)){
  const key=normalize(k);if(q===key||q.startsWith(key+' ')||q.endsWith(' '+key)||q.includes(' '+key+' ')){groups.push(v.split('|'));q=normalize(q.replace(key,' '))}
 }
 for(const token of q.split(/\s+/).filter(Boolean))groups.push(token==='chatgpt'?['chatgpt','chat gpt']:token==='giftcard'?['gift card']:token==='esim'?['esim','e sim']:[token]);
 return groups;
}
export function matchesSearch(p:Product,raw:string){
 if(!normalize(raw.slice(0,80)))return true;const hay=searchText(p);
 return queryGroups(raw).every(group=>group.some(term=>hay.includes(normalize(term))));
}
// Relevance for the default sort while searching: exact/prefix name hits
// first, then name word-starts, name contains, category, summary-only.
// Available items and featured rank only break ties, so a sold-out exact
// match never hides below an available summary-only mention.
export function searchScore(p:Product,raw:string){
 const groups=queryGroups(raw);if(!groups.length)return 0;
 const name=normalize(`${p.name_en} ${p.name_ar} ${p.id.replace(/-/g,' ')}`);
 const cat=normalize(p.category),sum=normalize(`${p.summary_ar} ${p.summary_en||''}`);
 let score=0;
 for(const group of groups){
  let best=0;
  for(const term of group){
   const t=normalize(term);if(!t)continue;
   if(name===t)best=Math.max(best,100);
   else if(name.startsWith(t+' ')||name.startsWith(t))best=Math.max(best,80);
   else if(name.includes(' '+t))best=Math.max(best,60);
   else if(name.includes(t))best=Math.max(best,45);
   else if(cat.includes(t))best=Math.max(best,20);
   else if(sum.includes(t))best=Math.max(best,10);
  }
  score+=best;
 }
 if(p.available)score+=2;
 score+=Math.min(p.featured_rank??0,50)/100;
 return score;
}
export const price=(p:Product,c:'EGP'|'USD',lang:Lang)=>p.selling_price_egp==null?(lang==='ar'?'السعر في البوت':'Price in the bot'):c==='EGP'?`${p.selling_price_egp.toLocaleString('en-US')} ${lang==='ar'?'جنيه':'EGP'}`:`$${(p.selling_price_egp/57).toFixed(2)}`;

const categoryAr:Record<string,string>={All:'الكل',AI:'ذكاء اصطناعي',Games:'ألعاب',Design:'تصميم',Services:'خدمات',Entertainment:'ترفيه وتعليم',API:'واجهات API',eSIM:'شرائح eSIM',Visa:'بطاقات Visa','Gift Cards':'بطاقات هدايا'};
export const categoryLabel=(value:string,lang:Lang)=>lang==='ar'?(categoryAr[value]||value):value;

function cleanArabic(value:string){
 let t=String(value||'').replace(/مفت��ح/g,'مفتاح').replace(/حسابك وحسابك/g,'حسابك')
  .replace(/\bFW\b/g,'').replace(/\bSW\b/g,'').replace(/\bNW\b/g,'').replace(/\b1DW\b/g,'').replace(/\bW1M\b/g,'')
  .replace(/\(\s*\)/g,'').replace(/\s{2,}/g,' ').trim();
 const pairs:[RegExp,string][]=[
  [/credit, no expiry stated/gi,'رصيد بدون تاريخ انتهاء مذكور'],[/perpetual \(one-time purchase, lifetime access, 1 pc\)/gi,'ترخيص دائم لجهاز واحد'],
  [/permanent/gi,'دائم'],[/lifetime/gi,'مدى الحياة'],[/full warranty/gi,'ضمان كامل'],[/no warranty/gi,'بدون ضمان'],
  [/tokens?\b/gi,'توكن'],[/credits?\b/gi,'كريديت'],[/months?\b/gi,'شهر'],[/days?\b/gi,'يوم'],[/years?\b/gi,'سنة'],
  [/account\b/gi,'حساب'],[/invite\b/gi,'دعوة'],[/official\b/gi,'رسمي'],[/premium\b/gi,'بريميوم'],[/plan\b/gi,'خطة'],
  [/key\b/gi,'مفتاح'],[/code\b/gi,'كود'],[/gift\b/gi,'هدية'],[/card\b/gi,'بطاقة'],[/subscription\b/gi,'اشتراك'],
  [/\(not steam\)/gi,'(مش Steam)'],[/\(admin\)/gi,'(إداري)'],[/\(slot\)/gi,'(مقعد)'],[/\(team\)/gi,'(فريق)'],[/\(edu\)/gi,'(تعليمي)'],
  [/غير محدد في القائمة/g,'تفاصيل الضمان داخل البوت قبل الطلب'],[/غير محدد من المتجر/g,'تفاصيل نوع الحساب داخل البوت قبل الطلب'],
  [/لا يوجد تاريخ انتهاء مذكور في الصفحة/g,'بدون تاريخ انتهاء مذكور'],[/غير محددة في القائمة/g,'المدة داخل البوت قبل الطلب'],
  [/لا يوجد ضمان مذكور في (?:صفحة الإعلان الحالية|صفحة المنتج)/g,'تفاصيل الضمان داخل البوت قبل الطلب'],
  [/حسب نص الإعلان حرفياً،?/g,''],[/حسب الإعلان —?/g,''],[/في عنوان الإعلان فقط،?/g,''],[/من البائع/g,'من المتجر'],
  [/بيانات دخول/g,'التسليم داخل البوت'],[/تسجيل الخروج/g,'الخروج من الحساب'],[/أول تسجيل دخول/g,'أول استخدام'],
 ];
 for(const[re,repl]of pairs)t=t.replace(re,repl);
 return t.replace(/\s+([،,.])/g,'$1').replace(/\s{2,}/g,' ').replace(/\s+[-–—|]$/,'').trim();
}

function cleanEnglish(value:string){
 let t=String(value||'').replace(/مفت��ح/g,'Key');
 const exact:Record<string,string>={
  'تفاصيل الضمان داخل البوت قبل الطلب':'Warranty details are shown in the bot before ordering',
  'تفاصيل الضمان داخل البوت قبل الطلب لكل منتج':'Warranty details for each item are shown in the bot before ordering',
  'تفاصيل نوع الحساب/التسليم داخل البوت قبل الطلب':'Account and delivery details are shown in the bot before ordering',
  'هدية Steam أو شراء مباشر على حسابك الشخصي':'Steam gift or direct purchase on your own account',
  'حساب خاص':'Private account','مفتاح لعبة':'Game key','شريحة إلكترونية eSIM':'eSIM','كود على الحساب الشخصي':'Code for your own account',
  'مفتاح':'Key','بطاقة هدية':'Gift card','شحن على ID اللعبة':'Top-up to your game ID','رصيد API':'API balance','رابط تفعيل':'Activation link',
  'كود تفعيل':'Activation code','حساب جاهز':'Ready account','مفتاح Steam':'Steam key','بطاقة افتراضية':'Virtual card',
  'باقة منتجات رقمية — التسليم يدوي':'Digital bundle — manual delivery','كارت هدية':'Gift card','حساب مفعّل أو إيميل العميل':'Activated account or activation on your email',
  'مفتاح ترخيص':'Licence key','رابط/دعوة تفعيل':'Activation link or invite','كود/مفتاح تفعيل':'Activation code or key',
  'شراء مباشر على حساب PSN أمريكي':'Direct purchase on a US PSN account','حساب جاهز — تفاصيله داخل البوت قبل الطلب':'Ready account — details in the bot before ordering',
  'اشتراك':'Subscription','كود تفعيل (CDK)':'Activation code (CDK)','رصيد رسمي لحسابك الشخصي':'Official balance for your own account',
  'دعوة على الإيميل الشخصي':'Invite to your own email','مفتاح ترخيص أصلي':'Original licence key','رصيد نجوم':'Stars balance',
  'شحن على حساب اللعبة':'Top-up to your game account','رصيد كريديت':'Credit balance','حساب مشترك':'Shared account','هدية على حساب ستيم':'Gift to your Steam account',
  'كود':'Code','حساب تعليمي':'Education account','كود هدية':'Gift code','شريحة eSIM':'eSIM','خدمة':'Service','وصول API':'API access','كود استرداد':'Redemption code',
  'دائم':'Permanent','شهر واحد':'1 month','كود دائم':'Permanent code','سنة كاملة':'1 year','سنة واحدة':'1 year','مدى الحياة':'Lifetime','مرة واحدة':'One-time',
  'ضمان وصول كود QR سليم وشغال — بعد التفعيل لا يوجد استبدال':'Valid working QR code guaranteed; no replacement after activation',
  'ضمان كامل طوال مدة الاشتراك — استبدال أو استرجاع لو وقف قبل انتهاء المدة':'Full warranty for the subscription period — replacement or refund if it stops early',
  'شحن رسمي على الـ ID':'Official top-up to your ID','بدون ضمان بعد التسليم':'No warranty after delivery',
  'ضمان وصول بيانات البطاقة سليمة وبرصيدها الكامل — بعد التسليم والاستخدام لا يوجد استبدال':'Valid card details with the full balance guaranteed; no replacement after delivery and use',
  'ضمان وصول بيانات البطاقة سليمة وشغالة — بعد التسليم والاستخدام لا يوجد استبدال':'Valid working card details guaranteed; no replacement after delivery and use',
  'بدون استرجاع بعد تسليم الكود/الرابط':'No refund after the code or link is delivered','ضمان كامل (FW)':'Full warranty',
  'ضمان داخل البوت قبل الطلب (SW)':'Warranty details are shown in the bot before ordering',
  'الرصيد غير قابل للاسترداد بعد التسليم — تأكد من حسابك وحسابك قبل الطلب':'Balance is non-refundable after delivery; check your account before ordering',
  'غير محدد في القائمة':'Warranty details are shown in the bot before ordering','بدون ضمان (NW)':'No warranty','بدون ضمان بعد التفعيل':'No warranty after activation',
  'ضمان كامل طوال السنة':'Full warranty for the full year','ضمان كامل':'Full warranty','بدون ضمان':'No warranty','بدون ضمان محدد':'No specific warranty stated',
 };
 if(exact[t.trim()])return exact[t.trim()];
 const pairs:[RegExp,string][]=[
  [/المدة/g,'the period'],[/لمدة/g,'for a period of'],[/كارت/g,'card'],[/يوجد/g,'is'],[/والصلاحيات/g,'and permissions'],[/الصلاحيات/g,'permissions'],[/تسجيل/g,'sign-in'],[/بيانات/g,'details'],[/تفاصيله/g,'Details'],[/إنشاء/g,'creation'],[/تغير/g,'change'],[/اشتغلتش/g,'does not work'],[/تُتحقق/g,'verified'],[/يسبق له/g,'has previously had'],[/دفع/g,'payment'],[/مغطاة/g,'covered'],[/متغطي/g,'covered'],[/بـ/g,'with'],[/أخطاء/g,'errors'],[/عدم الالتزام بذلك/g,'not following this'],[/الالتزام/g,'compliance'],[/الصفحة/g,'page'],[/القائمة/g,'list'],[/متصفح/g,'browser'],[/لحسابك/g,'for your account'],[/الكريديت/g,'credits'],[/تفاصيل/g,'Details'],[/الطلب/g,'ordering'],[/نفس اليوم/g,'the same day'],[/نفس/g,'same'],[/اليوم/g,'day'],[/والضمان/g,'and warranty'],[/بشرط التحقق برقم هاتف/g,'subject to phone verification'],[/الصلاحية/g,'validity'],[/غير قابلة للاسترجاع/g,'non-refundable'],[/قابلة/g,'able'],[/تاني/g,'another'],[/والتفعيل/g,'and activation'],[/سياسة/g,'policy'],[/تفعيله/g,'its activation'],[/للروابط/g,'for links'],[/ووسيلة/g,'and method'],[/الدعوة/g,'the invite'],[/فترة/g,'period'],[/دخول/g,'access'],[/تجهيز/g,'setup'],[/أولاً/g,'first'],[/بالضمان/g,'by the warranty'],[/مايكروسوفت/g,'Microsoft'],[/الناجح/g,'successful'],[/وآخر/g,'and the final'],[/بدون/g,'without'],[/غير/g,'not'],[/(^|\s)ولا(?=\s|$)/g,'$1nor'],[/(^|\s)لا(?=\s|$)/g,'$1no'],[/(^|\s)لم(?=\s|$)/g,'$1not'],[/(^|\s)ما(?=\s|$)/g,'$1'],[/دائمة/g,'Permanent'],[/رسمية/g,'official'],[/عائلية/g,'family'],[/التسليم/g,'delivery'],[/تسليم/g,'delivery'],[/استرداد/g,'refund'],[/المستخدمة/g,'used'],[/مشروط/g,'requires'],[/المشغّل/g,'operator'],[/حسابات/g,'accounts'],[/الحسابات/g,'Accounts'],[/الاشتراك/g,'the subscription'],[/الضمان/g,'the warranty'],[/الحساب/g,'the account'],[/الكود/g,'the code'],[/الرابط/g,'the link'],[/المنتج/g,'the product'],[/الاستلام/g,'receipt'],[/الدخول/g,'access'],[/الاستخدام/g,'use'],[/المدة/g,'the period'],[/التفعيل/g,'activation'],[/الشريحة/g,'the eSIM'],[/الشبكة/g,'network'],[/جهة/g,'side'],[/عطل/g,'fault'],[/بسبب/g,'because of'],[/ما اشتغلتش/g,'does not work'],[/يخلص/g,'ends'],[/قيمة/g,'value of'],[/نهائية/g,'final'],[/نسيان/g,'forgetting'],[/طول/g,'throughout'],[/كامل/g,'full'],[/تاريخ/g,'date'],[/انتهاء/g,'expiry'],
  [/تفاصيل الضمان داخل البوت قبل الطلب لكل منتج/g,'Warranty details for each item are shown in the bot before ordering'],
  [/تفاصيل الضمان داخل البوت قبل الطلب/g,'Warranty details are shown in the bot before ordering'],
  [/تفاصيل نوع الحساب\/التسليم داخل البوت قبل الطلب/g,'Account and delivery details are shown in the bot before ordering'],
  [/تفاصيل المقاعد والصلاحيات داخل البوت قبل الطلب/g,'Seat and permission details are shown in the bot before ordering'],
  [/تفاصيل الصلاحيات داخل البوت قبل الطلب/g,'Permission details are shown in the bot before ordering'],
  [/تفاصيل الشروط داخل البوت قبل الطلب/g,'Terms are shown in the bot before ordering'],
  [/تفاصيله داخل البوت قبل الطلب/g,'Details are shown in the bot before ordering'],
  [/هدية Steam أو شراء مباشر على حسابك الشخصي/g,'Steam gift or direct purchase on your own account'],
  [/شراء مباشر على حساب/g,'Direct purchase on a'],[/على حسابك الشخصي/g,'on your own account'],[/على حسابك/g,'on your account'],
  [/على الإيميل الشخصي/g,'to your own email'],[/على الإيميل/g,'by email'],[/بالإيميل/g,'by email'],[/إيميل العميل/g,'your email'],[/الإيميل/g,'email'],[/إيميل/g,'email'],
  [/حساب إداري \(Admin\)/g,'Admin account'],[/حساب أدمن/g,'Admin account'],[/مقعد\/Slot/g,'Seat'],[/مقعد في فريق عمل/g,'Team seat'],
  [/حساب\/مقعد فريق/g,'Team account or seat'],[/دعوة\/مقعد عائلي/g,'Family invite or seat'],[/مقعد\/دعوة عائلية/g,'Family seat or invite'],
  [/اشتراك فريق \(Team\)/g,'Team subscription'],[/دعوة تعليمية \(Edu\)/g,'Education invite'],[/اشتراك تعليمي \(Edu\)/g,'Education subscription'],
  [/حساب خاص جاهز/g,'Ready private account'],[/حساب خاص/g,'Private account'],[/حساب مشترك/g,'Shared account'],[/حساب جاهز موثّق/g,'Verified ready account'],
  [/حساب جاهز مفعّل/g,'Activated ready account'],[/حساب جاهز/g,'Ready account'],[/حساب موثّق/g,'Verified account'],[/حساب تعليمي/g,'Education account'],
  [/حساب مجاني/g,'Free account'],[/حساب كامل/g,'Full account'],[/حساب بريد إلكتروني/g,'Email account'],[/حساب/g,'account'],
  [/شريحة إلكترونية/g,'eSIM'],[/شريحة/g,'eSIM'],[/بطاقة افتراضية/g,'Virtual card'],[/بطاقة هدية/g,'Gift card'],[/كارت هدية/g,'Gift card'],[/بطاقة/g,'Card'],
  [/مفتاح ترخيص أصلي/g,'Original licence key'],[/مفتاح ترخيص/g,'Licence key'],[/مفتاح لعبة/g,'Game key'],[/مفتاح تفعيل/g,'Activation key'],[/مفتاح/g,'Key'],
  [/كود تفعيل/g,'Activation code'],[/كود هدية/g,'Gift code'],[/كود شحن/g,'Top-up code'],[/كود استرداد/g,'Redemption code'],[/كود/g,'Code'],
  [/رابط\/دعوة تفعيل/g,'Activation link or invite'],[/رابط دعوة/g,'Invite link'],[/رابط تفعيل/g,'Activation link'],[/دعوة عائلية/g,'Family invite'],[/دعوة/g,'Invite'],
  [/اشتراك/g,'Subscription'],[/باقة منتجات رقمية/g,'Digital bundle'],[/التسليم يدوي/g,'manual delivery'],[/شحن رصيد/g,'Balance top-up'],[/شحن/g,'Top-up'],
  [/رصيد API/g,'API balance'],[/رصيد نجوم/g,'Stars balance'],[/رصيد كريديت/g,'Credit balance'],[/رصيد رسمي/g,'Official balance'],[/رصيد/g,'Balance'],
  [/ضمان كامل طوال مدة الاشتراك/g,'Full warranty for the subscription period'],[/ضمان كامل/g,'Full warranty'],[/بدون ضمان/g,'No warranty'],
  [/ضمان التفعيل فقط/g,'Activation warranty only'],[/ضمان تفعيل/g,'Activation warranty'],[/ضمان/g,'Warranty'],
  [/استبدال أو استرجاع/g,'replacement or refund'],[/استبدال/g,'replacement'],[/استرجاع/g,'refund'],[/لا يوجد/g,'no'],[/مفيش/g,'no'],
  [/بعد التفعيل/g,'after activation'],[/بعد التسليم/g,'after delivery'],[/بعد الاستلام/g,'after receipt'],[/من الاستلام/g,'from receipt'],[/من التسليم/g,'from delivery'],
  [/طوال مدة الاشتراك/g,'for the subscription period'],[/طوال السنة/g,'for the full year'],[/طوال مدة الاستخدام/g,'for the period of use'],
  [/سنة كاملة/g,'1 year'],[/سنة واحدة/g,'1 year'],[/سنتان/g,'2 years'],[/سنتين/g,'2 years'],[/سنوات/g,'years'],[/سنة/g,'year'],
  [/شهر واحد/g,'1 month'],[/شهرين/g,'2 months'],[/شهران/g,'2 months'],[/أشهر/g,'months'],[/شهور/g,'months'],[/شهر/g,'month'],
  [/يوم واحد/g,'1 day'],[/يومين/g,'2 days'],[/يومان/g,'2 days'],[/أيام/g,'days'],[/يوم/g,'day'],
  [/ساعة واحدة/g,'1 hour'],[/ساعات/g,'hours'],[/ساعة/g,'hour'],[/أسبوع/g,'week'],
  [/دائم/g,'Permanent'],[/مدى الحياة/g,'Lifetime'],[/مرة واحدة/g,'One-time'],[/بدون انتهاء/g,'No expiry'],[/غير محددة/g,'Not specified'],[/غير محدد/g,'Not specified'],
  [/أجهزة/g,'devices'],[/جهاز واحد/g,'1 device'],[/جهاز/g,'device'],[/مقاعد/g,'seats'],[/مقعد/g,'seat'],[/مستخدمين/g,'users'],
  [/جوهرة/g,'gems'],[/ماسة/g,'diamonds'],[/كريستال/g,'crystals'],[/عملة/g,'coins'],[/كوينز/g,'coins'],[/نقطة/g,'points'],[/نجمة/g,'stars'],
  [/كريديت/g,'credits'],[/توكن/g,'tokens'],[/دعوة/g,'invites'],[/مليار/g,'billion'],[/ألف/g,'thousand'],
  [/نسخة/g,'Edition'],[/اللعبة الأساسية/g,'base game'],[/حزمة/g,'pack'],[/حزم/g,'packs'],[/ليس Steam/g,'not Steam'],[/ويندوز فقط/g,'Windows only'],
  [/أمريكي/g,'US'],[/مصري/g,'Egypt'],[/رسمي/g,'official'],[/موثّق/g,'verified'],[/خاص/g,'private'],[/جاهز/g,'ready'],[/مفعّل/g,'activated'],
  [/بدون كارت/g,'no card required'],[/هدية دائمة/g,'Permanent gift'],[/هدية/g,'Gift'],[/خدمة لمرة واحدة/g,'One-time service'],[/خدمة/g,'Service'],[/لمرة واحدة/g,'one-time'],[/،/g,','],[/؛/g,';'],[/ترخيص دائم/g,'Permanent licence'],[/ترخيص/g,'licence'],[/إضافة دائمة/g,'Permanent add-on'],[/إضافة/g,'add-on'],[/دائمتان/g,'two permanent add-ons'],[/ضمن باقة الطالب/g,'included in the student bundle'],[/ضمن الباقة/g,'included in the bundle'],[/باقة/g,'bundle'],[/تحديثات/g,'updates'],[/سنين/g,'years'],[/لجهاز واحد/g,'for 1 device'],[/ماين كوين/g,'Minecoins'],[/توايلايت باس/g,'Twilight Pass'],[/دولار/g,'dollars'],[/صالح/g,'valid'],[/استخدمه/g,'use it'],[/نفس اليوم/g,'the same day'],[/انتهاء الصلاحية/g,'expiry'],[/ذهبي/g,'Gold'],[/مجاني/g,'free'],[/فقط/g,'only'],[/أول/g,'first'],[/الوصول/g,'Access'],[/يناير/g,'January'],[/إنشاء الطلب/g,'order creation'],[/بشرط/g,'subject to'],[/التحقق/g,'verification'],[/رقم هاتف/g,'phone number'],[/لكل جزء/g,'for each item'],[/غير قابلة للاسترجاع/g,'non-refundable'],[/اتفعّل|اتفعل/g,'activated'],[/على جهاز تاني/g,'on another device'],[/كوبون/g,'Coupon'],[/تفعيل/g,'activation'],[/رسمية/g,'official'],[/العميل/g,'your'],[/موجود أصلًا جوه العائلة/g,'already in the family'],[/تحقق/g,'verification'],[/عبر/g,'through'],[/إضافة متصفح/g,'browser extension'],[/طرف ثالث/g,'third-party'],[/ليست/g,'not'],[/ليس/g,'not'],[/بدون DRM/g,'DRM-free'],[/تسجيل دخول/g,'Access'],[/مش/g,'not'],[/يُحدد بعد التوفير/g,'Details are shown in the bot before ordering'],[/لا يوجد تاريخ انتهاء مذكور في الصفحة/g,'No expiry date stated'],[/غير محددة في القائمة/g,'Duration shown in the bot before ordering'],[/حسابك وحسابك/g,'your account'],[/بيانات دخول/g,'delivery through the bot'],[/تسجيل الخروج/g,'signing out'],[/أول تسجيل دخول/g,'first use'],[/لازم تغير/g,'change'],[/لازم تدخل/g,'use it'],[/لازم/g,'must'],[/تأكد إن/g,'check that'],[/فاتأكد/g,'check'],[/شغال/g,'working'],[/سليم/g,'valid'],[/نهائي/g,'final'],[/البيع/g,'sale'],[/المبيعات/g,'sales'],[/جديد/g,'new'],[/لم يسبق له/g,'has not previously had'],[/وسيلة دفع/g,'payment method'],[/مطلوبة/g,'required'],[/إلى/g,'to'],[/غلط/g,'wrong'],[/أثناء التجربة/g,'during the trial'],[/المستخدمة/g,'used'],[/روابط/g,'links'],[/رابط/g,'link'],[/إذا/g,'if'],[/توقف/g,'stops'],[/اتقفل/g,'is closed'],[/وقف/g,'stops'],[/يرجع يتفعّل/g,'is reactivated'],[/الفلوس ترجع/g,'the payment is refunded'],[/تعذر/g,'is not possible'],[/قيمة المدة غير المستخدمة/g,'the unused period'],[/رد/g,'refund of'],[/اختبار|اختبر/g,'test'],[/فور/g,'immediately after'],[/نجاح/g,'successful'],[/فشل/g,'fails'],[/طوال/g,'throughout'],[/مدة/g,'period'],[/مشروط بـ/g,'requires'],[/أمريكي/g,'US'],[/قبل أول دخول/g,'before first use'],[/تجهيز الحساب أولاً/g,'account setup first'],[/أخطاء عدم الالتزام بذلك/g,'errors from not following this'],[/غير مغطاة/g,'are not covered'],[/نسيان/g,'forgetting'],[/غير متغطي/g,'is not covered'],[/تحت المراجعة/g,'under review'],[/سياسة الاسترداد\/الاستبدال/g,'refund and replacement policy'],[/لم تُتحقق بعد/g,'has not been verified yet'],[/إلغاء/g,'cancellation'],[/قبل التفعيل/g,'before activation'],[/الشريحة ما اشتغلتش/g,'the eSIM does not work'],[/بسبب عطل من جهة الشبكة\/المشغّل/g,'because of a network or operator fault'],[/مرة واحدة/g,'once'],[/فترة الضمان/g,'the warranty period'],[/آخر/g,'the final'],[/غير مغطاة/g,'are not covered'],[/الوصول/g,'access'],[/ويندوز/g,'Windows'],[/بدعوة/g,'by invite'],[/لموقع واحد/g,'for 1 website'],[/موسم واحد/g,'1 season'],[/روبوكس/g,'Robux'],[/لمدة/g,'for'],[/بالـ/g,'by '],[/و(?=[A-Z])/g,'and '],[/على حساب العميل/g,'on your account'],[/الشخصي/g,'own'],[/عائلي/g,'family'],[/التسليم/g,'delivery'],[/داخل البوت/g,'through the bot'],[/من المتجر/g,'from the store'],[/لحسابك/g,'to your account'],[/مفيش/g,'no'],[/المدة/g,'the period'],[/الكريديت/g,'credits'],[/العنوان/g,''],[/الوصف/g,''],[/الإعلان/g,''],[/صفحة/g,'page'],[/مذكور/g,'stated'],[/الحالية/g,'current'],[/حرفياً/g,'exactly'],[/نص/g,'wording'],[/شروط/g,'terms'],[/موضح/g,'specified'],[/لسه/g,'not yet'],[/نطاق/g,'scope'],[/دقيقة/g,'minutes'],[/كلمة/g,'word'],[/عنوان/g,'title'],[/خطة/g,'plan'],[/يلغي/g,'cancels'],[/أسبوع/g,'week'],[/تبديل/g,'replacement'],[/محدود/g,'limited'],[/المفتاح/g,'the key'],[/الحسابات/g,'Accounts'],[/البائع/g,'the store'],[/موثّق/g,'verified'],[/محدد/g,'specific'],[/ناجح/g,'successful'],[/الناجح/g,'successful'],[/تؤكد/g,'is confirmed'],[/لكل منتج/g,'for each item'],[/على/g,'on'],[/في/g,'in'],[/من/g,'from'],[/قبل/g,'before'],[/بعد/g,'after'],[/حسب/g,''],[/وال(?=[A-Z])/g,'and the '],[/بال(?=[A-Z])/g,'with the '],[/لل(?=[A-Z])/g,'for the '],[/ال(?=[A-Z])/g,'the '],[/ل(?=[A-Z0-9])/g,'for '],[/ب(?=[A-Z])/g,'by '],[/و(?=[A-Z])/g,'and '],[/ة(?=\s|$|[,.;:)])/g,''],[/تان(?=\s|$)/g,''],[/ات(?=\s|$)/g,'s'],[/و(?=[a-z])/g,'and '],[/ب(?=[a-z])/g,'by '],[/ال(?=[a-z])/g,'the '],[/ل(?=[a-z])/g,'for '],[/فا(?=[a-z])/g,'so '],[/Warranty full/g,'Full warranty'],[/month full/g,'full month'],[/account new/g,'new account'],[/sale final/g,'final sale'],[/without Warranty/g,'No warranty'],[/Warranty full month/g,'Full-month warranty'],
  [/حسب الوصف/g,''],[/حسب العنوان/g,''],[/حسب الإعلان/g,''],[/في القائمة/g,''],[/من البائع/g,'from the store'],[/سياسة مايكروسوفت/g,'Microsoft policy'],
  [/لازم/g,'must'],[/تأكد/g,'check'],[/قبل الطلب/g,'before ordering'],[/قبل الدفع/g,'before payment'],[/خلال/g,'within'],[/حتى/g,'until'],[/(^|\s)لو(?=\s|$)/g,'$1if'],[/(^|\s)أو(?=\s|$)/g,'$1or'],[/(^|\s)و(?=\s|$)/g,'$1and'],
 ];
 for(const[re,repl]of pairs)t=t.replace(re,repl);
 t=t.replace(/\b(\d+) day\b/g,(m,n)=>`${n} ${n==='1'?'day':'days'}`).replace(/\b(\d+) month\b/g,(m,n)=>`${n} ${n==='1'?'month':'months'}`).replace(/\b(\d+) year\b/g,(m,n)=>`${n} ${n==='1'?'year':'years'}`).replace(/\b(\d+) hour\b/g,(m,n)=>`${n} ${n==='1'?'hour':'hours'}`);t=t.replace(/\bFW\b|\bSW\b|\bNW\b|\b1DW\b|\bW1M\b/g,'').replace(/\(\s*\)/g,'').replace(/\s{2,}/g,' ').replace(/\s+([,.;])/g,'$1').replace(/^[\s\-–—|]+|[\s\-–—|]+$/g,'');
 // Unknown Arabic must never leak into an English label. The bot-confirmation
 // fallback is factual for account/delivery/warranty fields and safer than a
 // half-translated sentence.
 if(/[\u0600-\u06FF]/.test(t))return 'Details are shown in the bot before ordering';
 return t;
}
export const durationLabel=(value:string,lang:Lang)=>!value?(lang==='ar'?'المدة داخل البوت قبل الطلب':'Duration shown in the bot before ordering'):(lang==='ar'?cleanArabic(value):cleanEnglish(value));
export const accountLabel=(value:string,lang:Lang)=>!value?(lang==='ar'?'تفاصيل نوع الحساب داخل البوت قبل الطلب':'Account details are shown in the bot before ordering'):(lang==='ar'?cleanArabic(value):cleanEnglish(value));
export const warrantyLabel=(value:string,lang:Lang)=>!value?(lang==='ar'?'تفاصيل الضمان داخل البوت قبل الطلب':'Warranty details are shown in the bot before ordering'):(lang==='ar'?cleanArabic(value):cleanEnglish(value));

// Crash-proof storage: in-app webviews / private mode can throw on any
// localStorage access, and corrupted favorites JSON must never white-screen
// the catalogue. Fall back to in-memory session storage.
const memStore=new Map<string,string>();
export function storageGet(key:string):string|null{try{return localStorage.getItem(key)}catch{return memStore.get(key)??null}}
export function storageSet(key:string,value:string){memStore.set(key,value);try{localStorage.setItem(key,value)}catch{/* session-only */}}
export function parseFavorites(raw:string|null):string[]{try{const v=JSON.parse(raw||'[]');if(!Array.isArray(v))return[];return[...new Set(v.filter((x):x is string=>typeof x==='string'&&isValidProductId(x)))].slice(0,500)}catch{return[]}}

export function detailText(v:unknown,lang:Lang,fallback:string):string{const pick=(x:unknown):string=>typeof x==='string'?x:Array.isArray(x)?x.map(pick).filter(Boolean).join('\n'):x&&typeof x==='object'?pick((x as any)[lang]??(x as any).ar??(x as any).en??(x as any).text??(x as any).description??''):'';const t=pick(v).trim();return (t&&t!=='[object Object]'?t:fallback).slice(0,4000)}

export const isSteamProduct=(p:Pick<Product,'id'|'name_ar'|'name_en'>)=>/(^|[-_])steam($|[-_])/i.test(p.id)||/\bsteam\b/i.test(p.name_en)||/ستيم/.test(p.name_ar);
export const steamRegionNote=(lang:Lang)=>lang==='ar'?'تنبيه Steam: السعر المعروض لنسخة مصر/MENA فقط. قبل أي دفع، ابعت دولة حساب Steam (Store Country) بالظبط زي ما هي مكتوبة في Account Details، مش مكانك الحالي ولا دولة الـVPN. لو الدولة مختلفة، السعر ممكن يتغير أو Steam يمنع الهدية حسب المنطقة.':'Steam note: the shown price is for Egypt/MENA only; before any payment, send your Steam account country (Store Country) exactly as shown in Account Details, not your current location or VPN country. A different country may change the price or Steam may block the gift by region.';

// Static JSON is a trust boundary: a partial/hostile publish must never
// replace the last-good catalogue in the browser. Counts must agree with
// the rows, ids are unique/allowlisted, and the order URL is pinned.
export function validateCatalogue(d:unknown):Catalogue|null{
 if(!d||typeof d!=='object'||Array.isArray(d))return null;
 const c=d as Record<string,unknown>;
 if(c.brand!=='Kings Shop'||c.order_url!=='https://t.me/kings_shop_helper_bot')return null;
 if(!Array.isArray(c.products)||c.products.length<1||c.products.length>5000)return null;
 if(c.product_count!==c.products.length)return null;
 const ids=new Set<string>();let available=0;
 const str=(v:unknown,max:number)=>typeof v==='string'&&v.length<=max;
 for(const raw of c.products){
  if(!raw||typeof raw!=='object'||Array.isArray(raw))return null;
  const x=raw as Record<string,unknown>;
  if(typeof x.id!=='string'||!isValidProductId(x.id)||ids.has(x.id))return null;
  ids.add(x.id);
  if(!str(x.name_ar,300)||!str(x.name_en,300)||!str(x.summary_ar,2000)||(x.summary_en!==undefined&&!str(x.summary_en,2000)))return null;
  if(!str(x.category,60)||!str(x.duration,120)||!str(x.account_type,160)||!str(x.warranty,500)||!str(x.added_ts,40))return null;
  if(!(x.selling_price_egp===null||(typeof x.selling_price_egp==='number'&&Number.isFinite(x.selling_price_egp)&&x.selling_price_egp>=0&&x.selling_price_egp<=10000000)))return null;
  if(typeof x.available!=='boolean')return null;
  if(x.featured_rank!==undefined&&x.featured_rank!==null&&!(typeof x.featured_rank==='number'&&Number.isFinite(x.featured_rank)))return null;
  if(x.available)available++;
 }
 if(c.available_count!==available)return null;
 return d as Catalogue;
}
