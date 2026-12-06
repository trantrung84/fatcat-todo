"""Render localized raw app screens for store screenshots.
python3 tools/store_raw.py [lang ...]   -> /home/claude/storeraw/<lang>/{1..6}.png  (1170x2532)
langs: en vi ja ko zh zh-Hant fr de   (zh-Hant = zh UI converted with OpenCC s2twp)
"""
import asyncio, json, sys, os
from playwright.async_api import async_playwright

URL = "file:///home/claude/fatcat-todo/www/index.html"
OUT = "/home/claude/storeraw/"
T = {  # milk, report, yoga, mom, water, book, closet, trip, exam, bday, bill, meeting, market
 "en": ["Buy milk and fruit", "Send weekly report", "Yoga for 20 minutes", "Call mom", "Drink 2 liters of water",
        "Finish reading “The Alchemist”", "Tidy up the closet", "Plan a beach trip", "Math final exam", "Lily's birthday",
        "Pay electricity bill", "Project team meeting", "Weekend grocery run"],
 "vi": ["Đi mua sữa và trái cây", "Nộp báo cáo tuần", "Tập yoga 20 phút", "Gọi điện cho mẹ", "Uống đủ 2 lít nước",
        "Đọc xong cuốn “Nhà giả kim”", "Dọn lại tủ quần áo", "Lên kế hoạch du lịch Đà Lạt", "Thi học kỳ môn Toán",
        "Sinh nhật bạn Lan", "Đóng tiền điện", "Họp nhóm dự án", "Đi siêu thị cuối tuần"],
 "ja": ["牛乳と果物を買う", "週報を提出する", "ヨガを20分", "お母さんに電話", "水を2リットル飲む", "『アルケミスト』を読み終える",
        "クローゼットを片付ける", "温泉旅行の計画", "数学の期末試験", "さくらの誕生日", "電気代を払う", "プロジェクト会議", "週末の買い出し"],
 "ko": ["우유랑 과일 사기", "주간 보고서 제출", "요가 20분", "엄마한테 전화하기", "물 2리터 마시기", "『연금술사』 다 읽기",
        "옷장 정리하기", "제주도 여행 계획", "수학 기말고사", "지은이 생일", "전기요금 내기", "프로젝트 팀 회의", "주말 장보기"],
 "zh": ["买牛奶和水果", "提交周报", "瑜伽 20 分钟", "给妈妈打电话", "喝够 2 升水", "读完《牧羊少年奇幻之旅》",
        "整理衣柜", "计划海边旅行", "数学期末考试", "小雨的生日", "交电费", "项目组会议", "周末去超市"],
 "fr": ["Acheter du lait et des fruits", "Envoyer le rapport hebdo", "Yoga 20 minutes", "Appeler maman", "Boire 2 litres d'eau",
        "Finir « L'Alchimiste »", "Ranger le placard", "Préparer un week-end à la mer", "Examen de maths", "Anniversaire de Léa",
        "Payer la facture d'électricité", "Réunion d'équipe projet", "Courses du week-end"],
 "de": ["Milch und Obst kaufen", "Wochenbericht senden", "20 Minuten Yoga", "Mama anrufen", "2 Liter Wasser trinken",
        "„Der Alchimist“ zu Ende lesen", "Kleiderschrank aufräumen", "Strandurlaub planen", "Mathe-Abschlussprüfung",
        "Lenas Geburtstag", "Stromrechnung bezahlen", "Projekt-Teammeeting", "Wochenendeinkauf"],
}

def seed(lang, titles):
    t = json.dumps(titles, ensure_ascii=False)
    return f"""()=>{{const X={t};const td=todayStr();const T=(o)=>newTask(o);
S.settings.lang='{lang}';S.settings.theme='light';S.settings.palette='mochi';S.onboarded=true;
S.tasks=[
 T({{title:X[0],date:td,order:10,reminder:'17:30'}}),
 T({{title:X[1],date:td,order:20,priority:'high',dday:addDays(td,2)}}),
 T({{title:X[2],date:addDays(td,-14),order:30,repeat:{{type:'weekly',days:[0,2,4].map(k=>(new Date().getDay()+k)%7).sort(),end:null}}}}),
 T({{title:X[3],date:td,order:40,done:true}}),
 T({{title:X[4],date:addDays(td,-30),order:50,repeat:{{type:'daily',days:[],end:null}}}}),
 T({{title:X[5],date:null,order:10,pin:true}}),
 T({{title:X[6],date:null,order:20}}),
 T({{title:X[7],date:null,order:30}}),
 T({{title:X[8],date:addDays(td,5),order:10,dday:addDays(td,5),priority:'high'}}),
 T({{title:X[9],date:addDays(td,3),order:10,reminder:'09:00',dday:addDays(td,3)}}),
 T({{title:X[10],date:addDays(td,1),order:10}}),
 T({{title:X[11],date:addDays(td,1),order:20,reminder:'14:00'}}),
 T({{title:X[12],date:addDays(td,4),order:20}}),
];
S.tasks.filter(x=>x.repeat.type!=='none').forEach(x=>{{for(let i=1;i<10;i++)x.doneDates[addDays(td,-i)]=1}});
for(let i=1;i<12;i++){{const d=addDays(td,-i);S.tasks.push(T({{title:X[12],date:d,order:90,done:true}}))}}
save();U.view='home';U.sel=U.cursor=td;U.mode='week';render();
const o=document.querySelector('.onb');o&&o.remove();}}"""

async def to_hant(pg):
    import opencc
    cc = opencc.OpenCC("s2twp")
    texts = await pg.evaluate("""()=>{const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);const a=[];let n;while(n=w.nextNode())a.push(n.nodeValue);return a}""")
    conv = [cc.convert(x) for x in texts]
    await pg.evaluate("""(c)=>{const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n,i=0;while(n=w.nextNode()){if(c[i]!=null)n.nodeValue=c[i];i++}}""", conv)

async def one(b, lang):
    ui = "zh" if lang == "zh-Hant" else lang
    o = OUT + lang + "/"; os.makedirs(o, exist_ok=True)
    LOC={"en":"en-US","vi":"vi-VN","ja":"ja-JP","ko":"ko-KR","zh":"zh-CN","zh-Hant":"zh-TW","fr":"fr-FR","de":"de-DE"}
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, has_touch=True, locale=LOC[lang])
    pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(500)
    S = seed(ui, T[ui])
    async def shot(n):
        if lang == "zh-Hant": await to_hant(pg)
        await pg.screenshot(path=o + n)
    async def top():
        await pg.evaluate("document.querySelector('#main')&&(document.querySelector('#main').scrollTop=0)")
    # 1 all done (outcome)
    await pg.evaluate(S); await pg.wait_for_timeout(300)
    for _ in range(10):
        loc = pg.locator('ul[data-list=day] .row:not(.done) .ck')
        if await loc.count() == 0: break
        await loc.first.click(); await pg.wait_for_timeout(120)
    await top(); await pg.wait_for_timeout(260)
    await pg.evaluate("document.querySelector('#toast')&&(document.querySelector('#toast').style.display='none')")
    await shot("1.png")
    await pg.evaluate("document.querySelector('#toast')&&(document.querySelector('#toast').style.display='')")
    await pg.wait_for_timeout(1800)
    await pg.evaluate("document.querySelector('#toast')&&document.querySelector('#toast').classList.remove('show')")
    # 2 home today with reminders
    await pg.evaluate(S); await pg.wait_for_timeout(300); await top()
    await shot("2.png")
    # 3 month
    await pg.click('[data-act=mode][data-m=month]'); await pg.wait_for_timeout(350)
    await shot("3.png")
    await pg.click('[data-act=mode][data-m=week]'); await pg.wait_for_timeout(200)
    # 4 repeat / habit sheet
    await pg.locator('ul[data-list=day] .row .tbody').filter(has_text=T[ui][2]).click(); await pg.wait_for_timeout(450)
    await pg.click('.sheet #eR'); await pg.wait_for_timeout(450)
    await shot("4.png")
    await pg.evaluate("closeAll()"); await pg.wait_for_timeout(350)
    # 5 timeline (d-day)
    await pg.click('[data-act=view][data-v=timeline]'); await pg.wait_for_timeout(400)
    await shot("5.png")
    # 6 luxe theme home
    await pg.evaluate("S.settings.palette='luxe';save();U.view='home';render()"); await pg.wait_for_timeout(350); await top()
    await shot("6.png")
    print(lang, "errors:", errs or "none")
    await ctx.close()

async def main(langs):
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for l in langs: await one(b, l)
        await b.close()

asyncio.run(main(sys.argv[1:] or ["en", "vi", "ja", "ko", "zh", "zh-Hant", "fr", "de"]))
