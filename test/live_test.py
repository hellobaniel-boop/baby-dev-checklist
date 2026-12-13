#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""실서버(GitHub Pages) 검증 — HTTP 200, 3탭, 저장 영속성, 라이트/다크, 390/360/900px."""
import json
import os

from playwright.sync_api import sync_playwright

BASE = "https://hellobaniel-boop.github.io/baby-dev-checklist/"
URL = os.environ.get("LIVE_TARGET", BASE)   # Pages 캐시 우회용 ?v= 쿼리 허용
ORIGIN = "https://hellobaniel-boop.github.io"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHOTS = os.path.join(ROOT, "screenshots-live")
FONT = os.path.join(HERE, "fonts", "NotoSansKR.ttf")
os.environ["LD_LIBRARY_PATH"] = "/workspace/.chromedeps/usr/lib/x86_64-linux-gnu:" + os.environ.get("LD_LIBRARY_PATH", "")

passes, fails = [], []


def ok(name, cond, extra=""):
    (passes if cond else fails).append(name)
    print(("  ✓ " if cond else "  ✗ ") + name + (f"  → {extra}" if (extra != "" and not cond) else ""))


def add_font(page):
    if os.path.exists(FONT):
        page.add_style_tag(content="""
          @font-face{font-family:'PreviewSans';src:url('/test/fonts/NotoSansKR.ttf') format('truetype');font-weight:100 900;font-display:block}
          body,h1,h2,h3,.age,.vs-num,.gcard h2,.gi-date,.vg-head h3,.gbadge b{font-family:'PreviewSans',-apple-system,'Apple SD Gothic Neo',sans-serif !important}
        """)


def new_page(ctx):
    page = ctx.new_page()
    errors, requests, bad = [], [], []
    page.on("console", lambda m: errors.append((m.text, m.location.get("url", ""))) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(("pageerror: " + str(e), "")))
    page.on("request", lambda r: requests.append(r.url))
    page.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    resp = page.goto(URL, wait_until="networkidle")
    add_font(page)   # 검증용 한글 폰트(배포본 아님) → 이 요청의 404는 앱 오류가 아니다
    page.wait_for_timeout(500)
    return page, errors, requests, resp, bad


def main():
    os.makedirs(SHOTS, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR",
                                  timezone_id="Asia/Seoul", color_scheme="light")
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=ORIGIN)
        page, errors, requests, resp, bad = new_page(ctx)

        print("── 실서버 응답")
        ok("HTTP 200", resp.status == 200, resp.status)
        ok("제목", page.title().startswith("투아이 아기 발달 체크리스트"), page.title())
        for path, kind in (("manifest.webmanifest", "application/manifest+json"),
                           ("sw.js", "javascript"), ("icon-192.png", "image/png"),
                           ("icon-512.png", "image/png"), ("icon-maskable-512.png", "image/png"),
                           ("apple-touch-icon.png", "image/png")):
            r = ctx.request.get(ORIGIN + "/baby-dev-checklist/" + path)
            ok(f"{path} 200", r.status == 200, r.status)
        ok("manifest 연결", page.get_attribute('link[rel="manifest"]', "href") == "./manifest.webmanifest")
        man = ctx.request.get(ORIGIN + "/baby-dev-checklist/manifest.webmanifest").json()
        ok("manifest name/short_name", man.get("name") == "투아이 아기 발달 체크리스트" and man.get("short_name") == "아기발달체크",
           json.dumps(man, ensure_ascii=False)[:120])
        ok("manifest 아이콘 3종", len(man.get("icons", [])) == 3)
        ok("SW 등록", page.evaluate("navigator.serviceWorker.getRegistrations().then(r=>r.length)") == 1)
        ext = [u for u in requests if not u.startswith(ORIGIN)]
        ok("외부 요청 0", len(ext) == 0, ext[:3])

        print("── 첫 화면·3탭 (390px 라이트)")
        ok("가로 스크롤 없음", page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
           page.evaluate("document.documentElement.scrollWidth + '/' + window.innerWidth"))
        ok("모드 탭 3개", page.locator(".mode-tab").count() == 3)
        ok("기본 2개월", page.locator(".stage-tab.on").get_attribute("data-s") == "2m")
        ok("마일스톤 159", page.locator(".ms").count() == 159, page.locator(".ms").count())
        ok("접종 37행·34개", page.locator(".vitem").count() == 37 and "0/34" in page.locator("#vaxDone").inner_text())
        ok("시작 화면 비어있음(체크 0)", page.locator('#p-2m [data-done]').inner_text() == "0")
        page.screenshot(path=os.path.join(SHOTS, "live-01-cover.png"))

        print("── 발달 체크 저장")
        page.locator("#p-2m .ms").nth(0).click()
        page.locator("#p-2m .ms").nth(1).click()
        page.wait_for_timeout(200)
        ok("2개월 카운트 2", page.locator('[data-tabcount="2m"]').inner_text().startswith("2/"),
           page.locator('[data-tabcount="2m"]').inner_text())
        page.locator('[data-summary]').first.click()
        page.wait_for_timeout(250)
        ok("발달 요약 열림", page.locator("#sheet").is_visible())
        ok("요약에 항목", "말을 걸거나" in page.locator("#summary").inner_text())
        page.locator("#closeBtn").click()

        print("── 생일 계산기")
        page.locator("#birthBox summary").click()
        page.fill("#birthInput", "2024-06-10")
        page.locator("#birthSave").click()
        page.wait_for_timeout(500)
        ok("30개월 단계 이동", page.locator(".stage-tab.on").get_attribute("data-s") == "30m",
           page.locator(".stage-tab.on").get_attribute("data-s"))
        ok("child line", "지금" in page.locator("#childLine").inner_text() and "30개월" in page.locator("#childLine").inner_text(),
           page.locator("#childLine").inner_text())
        page.screenshot(path=os.path.join(SHOTS, "live-02-birth.png"))

        print("── 예방접종 체크")
        page.locator('.mode-tab[data-mode="vax"]').click()
        page.wait_for_timeout(300)
        ok("접종 탭 표시", page.locator("#view-vax").is_visible())
        ok("지금 시기 = 24~35개월", page.locator("#vg-g24 [data-vgnow]").is_visible())
        page.locator("#v-dtap1 .vcheck").click()
        page.fill("#v-dtap1 input[type=date]", "2026-09-02")
        page.dispatch_event("#v-dtap1 input[type=date]", "change")
        page.wait_for_timeout(250)
        ok("1/34 완료", "1/34" in page.locator("#vaxDone").inner_text(), page.locator("#vaxDone").inner_text())
        ok("2개월 배지 1/5", "1/5" in page.locator("#p-2m [data-vaxcount]").inner_text(),
           page.locator("#p-2m [data-vaxcount]").inner_text())
        page.locator("#vaxSummaryBtn").click()
        page.wait_for_timeout(250)
        vt = page.locator("#summary").inner_text()
        ok("접종 요약 내용", "DTaP 1차" in vt and "2026.09.02" in vt and "1/34" in vt)
        page.locator("#copyBtn").click()
        page.wait_for_timeout(250)
        ok("클립보드 복사", page.evaluate("navigator.clipboard.readText()") == vt)
        page.locator("#closeBtn").click()
        page.locator("#vg-g2").scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(SHOTS, "live-03-vax.png"))

        print("── 성장기록")
        page.locator('.mode-tab[data-mode="growth"]').click()
        page.wait_for_timeout(300)
        ok("빈 상태", page.locator("#gEmpty").is_visible())
        page.fill("#gDate", "2026-09-10")
        page.fill("#gHeight", "88.1")
        page.fill("#gWeight", "12.4")
        page.fill("#gClothes", "90호")
        page.fill("#gShoes", "130")
        page.fill("#gInterest", "공룡, 바나나")
        page.locator("#gSaveBtn").click()
        page.wait_for_timeout(300)
        page.fill("#gDate", "2026-12-10")
        page.fill("#gHeight", "92.3")
        page.fill("#gWeight", "13.1")
        page.fill("#gClothes", "100호")
        page.fill("#gShoes", "140")
        page.fill("#gInterest", "트럭 놀이")
        page.fill("#gMemo", "계단 오를 때 한 발만 써요")
        page.locator("#gSaveBtn").click()
        page.wait_for_timeout(400)
        ok("기록 2건", page.locator(".gitem").count() == 2)
        b = page.locator("#gBadges").inner_text()
        ok("변화량 +4.2cm / +0.7kg", "+4.2cm" in b and "+0.7kg" in b, b)
        ok("차트 path/circle", page.locator("#chHeight svg path").count() == 1 and
           page.locator("#chHeight svg circle").count() == 2)
        ok("기록 나이 30개월", "30개월" in page.locator(".gitem").first.inner_text(),
           page.locator(".gitem").first.inner_text())
        page.fill("#gDate", "2099-01-01")
        page.locator("#gSaveBtn").click()
        page.wait_for_timeout(200)
        ok("미래 날짜 거부", page.locator("#gErr").is_visible() and "오늘 이후" in page.locator("#gErr").inner_text(),
           page.locator("#gErr").inner_text())
        page.fill("#gDate", "2026-12-01")
        page.fill("#gHeight", "500")
        page.locator("#gSaveBtn").click()
        page.wait_for_timeout(200)
        ok("키 범위 거부", page.locator("#gErr").is_visible() and "30~200" in page.locator("#gErr").inner_text())
        ok("잘못된 기록은 저장 안 됨", page.locator(".gitem").count() == 2, page.locator(".gitem").count())
        page.screenshot(path=os.path.join(SHOTS, "live-04-growth.png"), full_page=True)

        print("── 새로고침 영속성")
        page.reload(wait_until="networkidle")
        add_font(page)
        page.wait_for_timeout(600)
        ok("성장 탭 유지", page.locator("#view-growth").is_visible())
        ok("기록 2건 유지", page.locator(".gitem").count() == 2)
        ok("발달 체크 유지", page.locator('[data-tabcount="2m"]').inner_text().startswith("2/"))
        ok("접종 체크 유지", "1/34" in page.locator("#vaxDone").inner_text())
        ok("생일 유지", "2024.06.10" in page.locator("#birthState").inner_text())
        page.locator('.mode-tab[data-mode="vax"]').click()
        page.wait_for_timeout(250)
        ok("접종일 유지", page.input_value("#v-dtap1 input[type=date]") == "2026-09-02")

        print("── 공유 폴백")
        page.locator("#shareBtn").click()
        page.wait_for_timeout(250)
        ok("공유 시트", page.locator("#shareSheet").is_visible())
        ok("공유 URL 정확", page.input_value("#shareUrl") == BASE)
        page.locator("#shareClose").click()

        print("── 화면 폭 360 / 900")
        page.set_viewport_size({"width": 360, "height": 780})
        page.wait_for_timeout(350)
        for m in ("dev", "vax", "growth"):
            page.locator(f'.mode-tab[data-mode="{m}"]').click()
            page.wait_for_timeout(300)
            ok(f"360 {m} 넘침 없음",
               page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
               page.evaluate(f"'{m} '+document.documentElement.scrollWidth+'/'+window.innerWidth"))
        page.set_viewport_size({"width": 900, "height": 1000})
        page.wait_for_timeout(400)
        for m in ("dev", "vax", "growth"):
            page.locator(f'.mode-tab[data-mode="{m}"]').click()
            page.wait_for_timeout(300)
            ok(f"900 {m} 넘침 없음",
               page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),
               page.evaluate(f"'{m} '+document.documentElement.scrollWidth+'/'+window.innerWidth"))
        page.locator('.mode-tab[data-mode="dev"]').click()
        page.screenshot(path=os.path.join(SHOTS, "live-05-900.png"))

        print("── 다크 모드 390")
        dark = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, locale="ko-KR",
                                   timezone_id="Asia/Seoul", color_scheme="dark")
        dpage, derrors, _, dresp, dbad = new_page(dark)
        ok("다크 200", dresp.status == 200)
        ok("다크 배경", dpage.evaluate("getComputedStyle(document.body).backgroundColor") != "rgb(251, 249, 241)")
        ok("다크 넘침 없음", dpage.evaluate("document.documentElement.scrollWidth <= window.innerWidth"))
        dpage.screenshot(path=os.path.join(SHOTS, "live-06-dark-cover.png"))
        dpage.locator('.mode-tab[data-mode="vax"]').click()
        dpage.wait_for_timeout(300)
        dpage.locator("#vg-g2").scroll_into_view_if_needed()
        dpage.wait_for_timeout(200)
        dpage.screenshot(path=os.path.join(SHOTS, "live-07-dark-vax.png"))
        dpage.locator('.mode-tab[data-mode="growth"]').click()
        dpage.wait_for_timeout(250)
        dpage.fill("#gDate", "2026-12-10")
        dpage.fill("#gHeight", "92.3")
        dpage.locator("#gSaveBtn").click()
        dpage.wait_for_timeout(200)
        dpage.fill("#gDate", "2026-09-10")
        dpage.fill("#gHeight", "88.1")
        dpage.locator("#gSaveBtn").click()
        dpage.wait_for_timeout(400)
        ok("다크 성장 차트", dpage.locator("#chHeight svg path").count() == 1)
        dpage.screenshot(path=os.path.join(SHOTS, "live-08-dark-growth.png"), full_page=True)

        print("── 콘솔·리소스")
        app_bad = [(c, u) for c, u in bad if "/test/fonts/" not in u]
        app_err = [e for e in errors if "/test/fonts/" not in e[1]]
        ok("앱 리소스 404 없음", len(app_bad) == 0, app_bad[:4])
        ok("라이트 콘솔 에러 0", len(app_err) == 0, json.dumps(app_err, ensure_ascii=False)[:300])
        ok("다크 리소스 404 없음", len([1 for c, u in dbad if "/test/fonts/" not in u]) == 0)
        ok("다크 콘솔 에러 0", len([e for e in derrors if "/test/fonts/" not in e[1]]) == 0,
           json.dumps(derrors, ensure_ascii=False)[:300])

        browser.close()

    print(f"\n통과 {len(passes)} · 실패 {len(fails)}")
    if fails:
        print("실패:", fails)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
