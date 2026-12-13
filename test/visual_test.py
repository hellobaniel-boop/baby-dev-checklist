#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""실제 Chromium으로 투아이 아기 발달 체크리스트를 검증하고 스크린샷을 남긴다."""
import functools
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "screenshots")
PORT = 8791
URL = f"http://127.0.0.1:{PORT}/index.html"
FONT = os.path.join(ROOT, "test", "fonts", "NotoSansKR.ttf")
LIBS = "/workspace/.chromedeps/usr/lib/x86_64-linux-gnu"
os.environ["LD_LIBRARY_PATH"] = LIBS + ":" + os.environ.get("LD_LIBRARY_PATH", "")


def serve():
    handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


fails, passes = [], []


def ok(name, cond, extra=""):
    (passes if cond else fails).append(name)
    print(("  ✓ " if cond else "  ✗ ") + name + (f"  → {extra}" if (extra != "" and not cond) else ""))


def add_font(page):
    if os.path.exists(FONT):
        page.add_style_tag(content="""
          @font-face{font-family:'PreviewSans';src:url('/test/fonts/NotoSansKR.ttf') format('truetype');font-weight:100 900;font-display:block}
          body,h1,h2,h3,.age,.vs-num,.gcard h2,.gi-date,.vg-head h3,.gbadge b{font-family:'PreviewSans',-apple-system,'Apple SD Gothic Neo',sans-serif !important}
        """)


def new_page(ctx, width):
    page = ctx.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.goto(URL, wait_until="networkidle")
    add_font(page)
    page.wait_for_timeout(350)
    return page, errors


def main():
    os.makedirs(SHOTS, exist_ok=True)
    os.makedirs(os.path.join(ROOT, "test", "fonts"), exist_ok=True)
    httpd = serve()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])

        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR",
                                  timezone_id="Asia/Seoul", color_scheme="light")
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=f"http://127.0.0.1:{PORT}")
        page, errors = new_page(ctx, 390)

        print("── 첫 화면 (390px, 라이트)")
        ok("제목", page.title().startswith("투아이 아기 발달 체크리스트"), page.title())
        ok("가로 스크롤 없음", page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
           page.evaluate("document.documentElement.scrollWidth + '/' + window.innerWidth"))
        ok("모드 탭 3개", page.locator(".mode-tab").count() == 3)
        ok("모드 라벨", page.eval_on_selector_all(".mode-tab", "e=>e.map(x=>x.textContent.trim())") ==
           ["📋 발달 · 검진", "💉 예방접종", "📏 성장기록"])
        ok("스테이지 탭 12개", page.locator(".stage-tab").count() == 12)
        ok("기본 2개월", page.locator(".stage-tab.on").get_attribute("data-s") == "2m",
           page.locator(".stage-tab.on").get_attribute("data-s"))
        ok("마일스톤 159개", page.locator(".ms").count() == 159, page.locator(".ms").count())
        ok("예방접종 37행", page.locator(".vitem").count() == 37, page.locator(".vitem").count())
        ok("접종 총계 0/34", "0/34" in page.locator("#vaxDone").inner_text(), page.locator("#vaxDone").inner_text())
        ok("생일 안내", "자동" in page.locator("#birthState").inner_text(), page.locator("#birthState").inner_text())
        ok("개인정보 안내", "내 폰 브라우저에만 저장" in page.locator(".privacy").inner_text())
        ok("브랜드 상단", "@twoai_mom" in page.locator(".brandline").inner_text())
        ok("브랜드 링크", page.locator(".brandline a").get_attribute("href") == "https://link.inpock.co.kr/twoai")
        page.screenshot(path=os.path.join(SHOTS, "01-cover-light.png"))

        print("── 발달 탭 동작")
        ok("2개월 예방접종 배지", "DTaP 1차" in page.locator("#p-2m .vaxbox").inner_text())
        page.locator('#p-2m .ms').first.click()
        page.wait_for_timeout(120)
        ok("체크 후 탭 카운트 1", "1/" in page.locator('[data-tabcount="2m"]').inner_text(),
           page.locator('[data-tabcount="2m"]').inner_text())
        page.screenshot(path=os.path.join(SHOTS, "02-dev-light.png"))

        print("── 생일 계산기")
        page.locator("#birthBox summary").click()
        page.fill("#birthInput", "2024-06-10")
        page.locator("#birthSave").click()
        page.wait_for_timeout(500)
        ok("지금 단계 30개월로 이동", page.locator(".stage-tab.on").get_attribute("data-s") == "30m",
           page.locator(".stage-tab.on").get_attribute("data-s"))
        ok("child line 표시", "30개월" in page.locator("#childLine").inner_text(), page.locator("#childLine").inner_text())
        ok("생일 저장 상태", "2024.06.10" in page.locator("#birthState").inner_text(), page.locator("#birthState").inner_text())
        page.screenshot(path=os.path.join(SHOTS, "03-birth-light.png"))

        print("── 새로고침 영속성")
        page.reload(wait_until="networkidle")
        add_font(page)
        page.wait_for_timeout(350)
        ok("생일 유지", "2024.06.10" in page.locator("#birthState").inner_text())
        ok("체크 유지", page.locator('[data-tabcount="2m"]').inner_text() != "0/11",
           page.locator('[data-tabcount="2m"]').inner_text())
        ok("저장된 생일로 30개월 열림", page.locator(".stage-tab.on").get_attribute("data-s") == "30m")

        print("── 예방접종 탭")
        page.locator('.mode-tab[data-mode="vax"]').click()
        page.wait_for_timeout(250)
        ok("예방접종 뷰 표시", page.locator("#view-vax").is_visible())
        ok("가로 스크롤 없음(접종)", page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
           page.evaluate("document.documentElement.scrollWidth + '/' + window.innerWidth"))
        ok("지금 시기 표시", page.locator("#vg-g24 [data-vgnow]").is_visible())
        page.locator("#v-dtap1 .vcheck").click()
        page.wait_for_timeout(150)
        page.fill("#v-dtap1 input[type=date]", "2026-09-02")
        page.dispatch_event("#v-dtap1 input[type=date]", "change")
        page.wait_for_timeout(200)
        ok("접종 체크 1/34", "1/34" in page.locator("#vaxDone").inner_text(), page.locator("#vaxDone").inner_text())
        ok("접종일 저장", page.input_value("#v-dtap1 input[type=date]") == "2026-09-02")
        page.locator("#vg-g2").scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(SHOTS, "04-vax-light.png"))
        page.locator("#vaxSummaryBtn").click()
        page.wait_for_timeout(250)
        ok("접종 요약 열림", page.locator("#sheet").is_visible())
        txt = page.locator("#summary").inner_text()
        ok("요약에 접종명", "DTaP 1차" in txt and "2026.09.02" in txt)
        ok("요약에 완료율", "1/34" in txt)
        page.locator("#copyBtn").click()
        page.wait_for_timeout(300)
        clip = page.evaluate("navigator.clipboard.readText()")
        ok("클립보드 복사", clip == txt, clip[:40])
        page.locator("#closeBtn").click()
        page.wait_for_timeout(150)

        print("── 성장기록 탭")
        page.locator('.mode-tab[data-mode="growth"]').click()
        page.wait_for_timeout(250)
        ok("빈 상태 안내", page.locator("#gEmpty").is_visible())
        ok("요약 숨김", not page.locator("#gSummary").is_visible())
        page.fill("#gDate", "2026-09-10")
        ok("기록 날짜 개월수", "개월" in page.locator("#gAgeHint").inner_text(), page.locator("#gAgeHint").inner_text())
        page.fill("#gHeight", "88.1")
        page.fill("#gWeight", "12.4")
        page.fill("#gClothes", "90호")
        page.fill("#gShoes", "130")
        page.fill("#gInterest", "공룡, 바나나")
        page.fill("#gMemo", "계단 오를 때 한 발만 써요")
        page.locator("#gSaveBtn").click()
        page.wait_for_timeout(300)
        ok("기록 1건", page.locator(".gitem").count() == 1, page.locator(".gitem").count())
        ok("요약 배지", page.locator("#gBadges").inner_text().count("키") >= 1)
        ok("차트는 1건일 때 숨김", not page.locator("#chHeight").is_visible())

        page.fill("#gDate", "2026-12-10")
        page.fill("#gHeight", "92.3")
        page.fill("#gWeight", "13.1")
        page.fill("#gClothes", "100호")
        page.fill("#gShoes", "140")
        page.fill("#gInterest", "트럭 놀이")
        page.fill("#gMemo", "")
        page.locator("#gSaveBtn").click()
        page.wait_for_timeout(400)
        ok("기록 2건", page.locator(".gitem").count() == 2, page.locator(".gitem").count())
        ok("키 변화 +4.2cm", "+4.2cm" in page.locator("#gBadges").inner_text(), page.locator("#gBadges").inner_text())
        ok("몸무게 변화 +0.7kg", "+0.7kg" in page.locator("#gBadges").inner_text(), page.locator("#gBadges").inner_text())
        ok("옷 사이즈 이전값", "90호" in page.locator("#gBadges").inner_text())
        ok("키 차트 표시", page.locator("#chHeight svg path").count() == 1)
        ok("차트 점 2개", page.locator("#chHeight svg circle").count() == 2, page.locator("#chHeight svg circle").count())
        page.screenshot(path=os.path.join(SHOTS, "05-growth-light.png"), full_page=True)

        print("── 수정·삭제·복사")
        page.locator('[data-gedit]').first.click()
        page.wait_for_timeout(200)
        ok("수정 모드", page.locator("#gSaveBtn").inner_text() == "수정 저장")
        page.fill("#gHeight", "92.5")
        page.locator("#gSaveBtn").click()
        page.wait_for_timeout(300)
        ok("수정 반영", "92.5" in page.locator(".gitem").first.inner_text(), page.locator(".gitem").first.inner_text())
        page.locator("#gCopyBtn").click()
        page.wait_for_timeout(250)
        gt = page.locator("#summary").inner_text()
        ok("성장 요약", "성장기록" in gt and "92.5" in gt and "트럭 놀이" in gt, gt[:60])
        page.locator("#closeBtn").click()
        page.locator('[data-gdel]').first.click()
        page.wait_for_timeout(150)
        ok("삭제 1차 확인", page.locator('[data-gdel]').first.inner_text() == "삭제?")
        page.locator('[data-gdel]').first.click()
        page.wait_for_timeout(300)
        ok("삭제 반영 1건", page.locator(".gitem").count() == 1, page.locator(".gitem").count())

        print("── 새로고침 후 성장 기록 유지")
        page.reload(wait_until="networkidle")
        add_font(page)
        page.wait_for_timeout(400)
        ok("성장 탭 유지", page.locator("#view-growth").is_visible())
        ok("기록 유지", page.locator(".gitem").count() == 1)

        print("── 공유 폴백")
        page.locator("#shareBtn").click()
        page.wait_for_timeout(250)
        ok("공유 시트", page.locator("#shareSheet").is_visible())
        ok("공유 URL", page.input_value("#shareUrl") == "https://hellobaniel-boop.github.io/baby-dev-checklist/")
        page.screenshot(path=os.path.join(SHOTS, "06-share.png"))
        page.locator("#shareClose").click()

        print("── 360px / 900px")
        page.set_viewport_size({"width": 360, "height": 780})
        page.wait_for_timeout(400)
        for m in ("dev", "vax", "growth"):
            page.locator(f'.mode-tab[data-mode="{m}"]').click()
            page.wait_for_timeout(250)
            ok(f"360px {m} 가로 스크롤 없음",
               page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
               page.evaluate(f"'{m} ' + document.documentElement.scrollWidth + '/' + window.innerWidth"))
        page.locator('.mode-tab[data-mode="dev"]').click()
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(SHOTS, "07-360-dev.png"))
        page.set_viewport_size({"width": 900, "height": 1000})
        page.wait_for_timeout(400)
        ok("900px 가로 스크롤 없음", page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
           page.evaluate("document.documentElement.scrollWidth + '/' + window.innerWidth"))
        page.screenshot(path=os.path.join(SHOTS, "08-900-dev.png"))
        page.locator('.mode-tab[data-mode="growth"]').click()
        page.wait_for_timeout(300)

        print("── 다크 모드 (390px)")
        dark = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, locale="ko-KR",
                                   timezone_id="Asia/Seoul", color_scheme="dark")
        dpage, derrors = new_page(dark, 390)
        ok("다크 배경", dpage.evaluate("getComputedStyle(document.body).backgroundColor") not in ("rgb(251, 249, 241)",),
           dpage.evaluate("getComputedStyle(document.body).backgroundColor"))
        ok("다크 가로 스크롤 없음", dpage.evaluate("document.documentElement.scrollWidth <= window.innerWidth"))
        dpage.screenshot(path=os.path.join(SHOTS, "09-cover-dark.png"))
        dpage.locator('.mode-tab[data-mode="growth"]').click()
        dpage.wait_for_timeout(200)
        dpage.fill("#gDate", "2026-12-10")
        dpage.fill("#gHeight", "92.3")
        dpage.fill("#gWeight", "13.1")
        dpage.locator("#gSaveBtn").click()
        dpage.wait_for_timeout(200)
        dpage.fill("#gDate", "2026-09-10")
        dpage.fill("#gHeight", "88.1")
        dpage.fill("#gWeight", "12.4")
        dpage.locator("#gSaveBtn").click()
        dpage.wait_for_timeout(400)
        ok("다크 성장 차트", dpage.locator("#chHeight svg path").count() == 1)
        dpage.screenshot(path=os.path.join(SHOTS, "10-growth-dark.png"), full_page=True)
        dpage.locator('.mode-tab[data-mode="vax"]').click()
        dpage.wait_for_timeout(250)
        dpage.locator("#vg-g2").scroll_into_view_if_needed()
        dpage.wait_for_timeout(150)
        dpage.screenshot(path=os.path.join(SHOTS, "11-vax-dark.png"))
        ok("다크 접종 가로 스크롤 없음", dpage.evaluate("document.documentElement.scrollWidth <= window.innerWidth"))

        print("── 콘솔 에러")
        ok("라이트 콘솔 에러 0", len(errors) == 0, json.dumps(errors, ensure_ascii=False)[:400])
        ok("다크 콘솔 에러 0", len(derrors) == 0, json.dumps(derrors, ensure_ascii=False)[:400])

        browser.close()

    httpd.shutdown()
    print(f"\n통과 {len(passes)} · 실패 {len(fails)}")
    if fails:
        print("실패:", fails)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
