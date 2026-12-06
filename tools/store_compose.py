"""Compose localized store screenshots from /home/claude/storeraw/<lang>/{1..6}.png
python3 tools/store_compose.py   -> store/l10n/<lang>/{play,iphone,iphone63,ipad}-N.jpg
"""
import asyncio, base64, re, os, sys
from playwright.async_api import async_playwright

ROOT = "/home/claude/fatcat-todo/"
RAW = "/home/claude/storeraw/"
html = open(ROOT + "www/index.html", encoding="utf-8").read()
fonts = "\n".join(re.findall(r"@font-face\{[^}]*\}", html))
b64 = lambda p: "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode()
BG = ["#DFF3E8", "#FFE3D8", "#FDEBD3", "#E9E3F7", "#DCEBFA", "#EFE7D2"]

CAP = {
 "en": [("Finish your day, make Mochi happy", "A to-do list that celebrates with you"),
        ("To-do list & reminders", "Alarm-style alerts so you never forget"),
        ("Monthly calendar planner", "A cat face shows how each day went"),
        ("Build daily habits", "Repeat tasks every day or on chosen days"),
        ("Count down to big days", "D-Day for exams, birthdays & trips"),
        ("10 cozy color themes", "Light & dark mode, including Luxe")],
 "vi": [("Xong việc, Mochi vui!", "Danh sách việc cần làm ăn mừng cùng bạn"),
        ("Việc cần làm & nhắc việc", "Reo như báo thức, không quên việc nào"),
        ("Lịch tháng gọn gàng", "Mặt mèo cho biết mỗi ngày bạn làm thế nào"),
        ("Tạo thói quen mỗi ngày", "Lặp lại việc hằng ngày hoặc theo thứ"),
        ("Đếm ngược ngày quan trọng", "D-Day cho kỳ thi, sinh nhật, chuyến đi"),
        ("10 theme màu dễ thương", "Sáng & tối, có cả Sang trọng đen-vàng")],
 "ja": [("やることを終えて、\n猫とお祝い！", "一緒に喜んでくれるToDoリスト"),
        ("ToDoリスト＆\nリマインダー", "目覚ましのように鳴るから忘れない"),
        ("月間カレンダーで\nひと目で", "猫の顔で毎日の達成度がわかる"),
        ("毎日の習慣づくりに", "毎日・曜日ごとに繰り返し"),
        ("大切な日まで\nカウントダウン", "試験・誕生日・旅行のD-Day"),
        ("かわいい10色のテーマ", "ライト＆ダーク、Luxeも")],
 "ko": [("할 일 끝! 뚱냥이와 축하해요", "함께 기뻐해 주는 투두리스트"),
        ("투두리스트 & 할 일 알림", "알람처럼 울려서 잊지 않아요"),
        ("한눈에 보는 월간 캘린더", "고양이 얼굴로 하루를 확인"),
        ("매일 습관 만들기", "매일 또는 원하는 요일에 반복"),
        ("중요한 날 디데이", "시험, 생일, 여행 카운트다운"),
        ("귀여운 컬러 테마 10가지", "라이트 & 다크, Luxe까지")],
 "zh": [("完成待办，\n胖猫陪你庆祝！", "会为你欢呼的待办清单"),
        ("待办清单 & 提醒", "像闹钟一样响，不再忘事"),
        ("月历一目了然", "小猫表情记录每天的完成度"),
        ("养成每日习惯", "每天或指定星期重复"),
        ("重要日子倒数日", "考试、生日、旅行 D-Day"),
        ("10 款可爱配色主题", "浅色/深色，还有黑金 Luxe")],
 "fr": [("Journée finie, chat ravi !", "Une to-do list qui fête avec vous"),
        ("Liste de tâches & rappels", "Une alarme pour ne rien oublier"),
        ("Calendrier du mois", "Une tête de chat pour chaque journée"),
        ("Créez vos habitudes", "Chaque jour ou les jours choisis"),
        ("Comptes à rebours", "Examens, anniversaires, voyages"),
        ("10 thèmes tout doux", "Clair, sombre et même Luxe")],
 "de": [("Tag geschafft, Katze happy!", "Eine To-do-Liste, die mit dir feiert"),
        ("To-do-Liste & Erinnerungen", "Klingelt wie ein Wecker – nichts vergessen"),
        ("Monatskalender auf einen Blick", "Ein Katzengesicht für jeden Tag"),
        ("Gewohnheiten aufbauen", "Täglich oder an gewählten Tagen"),
        ("Countdown für große Tage", "Prüfungen, Geburtstage, Reisen"),
        ("10 süße Farbthemen", "Hell, dunkel und sogar Luxus")],
}
import opencc
_cc = opencc.OpenCC("s2twp")
CAP["zh-Hant"] = [(_cc.convert(a), _cc.convert(b)) for a, b in CAP["zh"]]

# (tag, W, H, phone width in 1080-wide design units, top margin, scale)
SIZES = [("play", 1080, 1920, 690, 70), ("iphone", 1320, 2868, 900, 110),
         ("iphone63", 1206, 2622, 900, 110), ("ipad", 2064, 2752, 560, 60), ("duo", 1398, 2034, 520, 50)]

def page(lang, i, W, H, phw, mt):
    Z = W / 1080
    t, st = CAP[lang][i]
    cjk = lang in ("ja", "ko", "zh", "zh-Hant")
    tf = "'Baloo 2','Noto Sans CJK JP','Noto Sans CJK SC',sans-serif"
    css = f"""{fonts}
body{{margin:0}}.s{{width:1080px;height:{H/Z}px;zoom:{Z};position:relative;overflow:hidden;font-family:{tf};color:#4A2C24;display:flex;flex-direction:column;align-items:center;background:{BG[i]}}}
.t{{font-size:{84 if cjk else 88}px;font-weight:800;line-height:1.1;margin-top:110px;text-align:center;padding:0 56px;text-wrap:balance;word-break:keep-all;white-space:pre-line}}
.st{{font-family:'Nunito','Noto Sans CJK JP',sans-serif;font-weight:700;font-size:44px;color:#7E5D52;margin-top:22px;text-align:center;padding:0 70px;text-wrap:balance}}
.ph{{margin-top:{mt}px;width:{phw}px;border-radius:70px;border:16px solid #2B211E;box-shadow:0 40px 90px rgba(70,35,20,.28);overflow:hidden;background:#fff;flex:none}}
.ph img{{display:block;width:100%}}.dot{{position:absolute;border-radius:50%;opacity:.45;background:#fff}}"""
    img = b64(f"{RAW}{lang}/{i+1}.png")
    return f'<html><head><meta charset="utf-8"><style>{css}</style></head><body><div class="s"><div class="dot" style="width:420px;height:420px;left:-140px;top:-120px"></div><div class="dot" style="width:300px;height:300px;right:-90px;top:420px"></div><div class="t">{t}</div><div class="st">{st}</div><div class="ph"><img src="{img}"></div></div></body></html>'

async def main(langs):
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for tag, W, H, phw, mt in SIZES:
            pg = await b.new_page(viewport={"width": W, "height": H})
            for lang in langs:
                out = f"{ROOT}store/l10n/{lang}/"; os.makedirs(out, exist_ok=True)
                for i in range(6):
                    await pg.set_content(page(lang, i, W, H, phw, mt)); await pg.wait_for_timeout(150)
                    png = f"{out}{tag}-{i+1}.png"; await pg.screenshot(path=png)
                    from PIL import Image
                    Image.open(png).convert("RGB").save(png[:-4] + ".jpg", quality=92, optimize=True); os.remove(png)
            await pg.close()
        await b.close()

ONLY = os.environ.get("ONLY")
if ONLY: SIZES = [x for x in SIZES if x[0] in ONLY.split(",")]
asyncio.run(main(sys.argv[1:] or list(CAP)))
