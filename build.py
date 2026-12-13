#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build work/baby-dev-checklist/index.html — 투아이 아기 발달 체크리스트 (공개 PWA).

데이터
  · 발달 마일스톤 / 건강검진: data_stages.py (CDC 2022, 12단계 159개)
  · 국가예방접종: 질병관리청 예방접종도우미 표준예방접종일정표(2025) + NIP 사업 안내
    (2025-26절기 인플루엔자 안내, PCV20 2025-10-01 도입 보도자료)
"""
import json
import os

from data_stages import STAGES, TOTAL_MILESTONES

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "index.html")
TPL = os.path.join(HERE, "template.html")

DOMAINS = [
    ("social", "💛", "사회성·정서"),
    ("lang", "💬", "언어·의사소통"),
    ("cog", "🧠", "인지"),
    ("move", "🏃", "대근육·소근육"),
]
DEFAULT_STAGE = "2m"

# ── 국가예방접종 (무료 NIP 19종 중 영유아·어린이 표준일정) ─────────────────
def v(id, name, sub, free=1, seasonal=0, counted=1):
    return dict(id=id, name=name, sub=sub, free=free, seasonal=seasonal, counted=counted)


VGROUPS = [
    dict(key="g0", title="출생 직후 ~ 1개월", when="출생 · 생후 4주 이내", rng=(0, 1), counted=1,
         note="B형간염 1차는 출생 후 12시간 이내가 권장이에요. BCG는 피내용이 무료이고, 경피용은 선택접종(자부담)이에요.",
         items=[
             v("hepb1", "B형간염 1차", "출생 직후 12시간 이내 권장"),
             v("bcg", "BCG(결핵) 피내용", "생후 4주 이내 · 3개월 이상은 결핵검사(TST) 음성 확인 후 지원"),
             v("hepb2", "B형간염 2차", "생후 1개월"),
         ]),
    dict(key="g2", title="2개월", when="", rng=(2, 3), counted=1,
         note="DTaP·IPV·Hib·PCV·로타바이러스 1차를 같은 날 함께 맞는 경우가 많아요. 로타 1차는 생후 14주 6일을 넘기면 시작할 수 없어요.",
         items=[
             v("dtap1", "DTaP 1차", "디프테리아·파상풍·백일해"),
             v("ipv1", "폴리오(IPV) 1차", "소아마비"),
             v("hib1", "Hib 1차", "b형헤모필루스인플루엔자(뇌수막염)"),
             v("pcv1", "폐렴구균(PCV) 1차", "13가·15가·20가 모두 무료"),
             v("rv1", "로타바이러스 1차", "로타릭스(1가) 또는 로타텍(5가)"),
         ]),
    dict(key="g4", title="4개월", when="", rng=(4, 5), counted=1,
         note="1차와 같은 제품으로 맞아요. 로타는 1차에 맞은 백신으로 끝까지 접종해요.",
         items=[
             v("dtap2", "DTaP 2차", "디프테리아·파상풍·백일해"),
             v("ipv2", "폴리오(IPV) 2차", "소아마비"),
             v("hib2", "Hib 2차", "b형헤모필루스인플루엔자"),
             v("pcv2", "폐렴구균(PCV) 2차", "폐렴·중이염·수막염"),
             v("rv2", "로타바이러스 2차", "1차와 같은 제품"),
         ]),
    dict(key="g6", title="6개월", when="", rng=(6, 8), counted=1,
         note="B형간염 3차는 0·1·6개월 일정의 마지막이에요. 로타 3차는 5가 백신(로타텍)만 해당하고, 1가(로타릭스)는 2회로 완료돼요. 로타는 2~3차까지 생후 8개월 0일 전에 마쳐야 해요.",
         items=[
             v("dtap3", "DTaP 3차", "디프테리아·파상풍·백일해"),
             v("ipv3", "폴리오(IPV) 3차", "소아마비"),
             v("hib3", "Hib 3차", "b형헤모필루스인플루엔자"),
             v("pcv3", "폐렴구균(PCV) 3차", "폐렴·중이염·수막염"),
             v("hepb3", "B형간염 3차", "1·2차와 같은 0·1·6개월 일정"),
             v("rv3", "로타바이러스 3차", "5가(로타텍)만 · 1가는 2회로 완료"),
         ]),
    dict(key="gflu", title="6개월부터 매년", when="매년 가을~겨울", rng=(6, 155), counted=1,
         note="2025-26절기 무료 대상은 생후 6개월~13세예요. 6개월~9세 미만에서 처음 맞으면 4주 간격 2회, 그 뒤로는 매년 1회예요.",
         items=[
             v("flu", "인플루엔자(독감)", "생후 6개월부터 매년 · 첫 해는 4주 간격 2회", seasonal=1),
         ]),
    dict(key="g12", title="12~15개월", when="", rng=(12, 15), counted=1,
         note="폐렴구균은 2025년 10월부터 20가(PCV20)도 무료예요. 13가로 시작했으면 20가로 교차접종이 가능하고, 15가로 시작했으면 같은 백신으로 마무리하는 게 권장돼요.",
         items=[
             v("hib4", "Hib 4차", "12~15개월 추가접종"),
             v("pcv4", "폐렴구균(PCV) 4차", "13가·15가·20가"),
             v("mmr1", "MMR 1차", "홍역·볼거리·풍진"),
             v("var1", "수두 1차", "12~15개월 1회"),
         ]),
    dict(key="g1223", title="12~23개월", when="1차 접종", rng=(12, 23), counted=1,
         note="일본뇌염은 사백신(총 5회)과 생백신(총 2회) 중 하나를 골라 접종해요. 두 백신의 교차접종은 권장하지 않아요.",
         items=[
             v("hepa1", "A형간염 1차", "12~23개월 · 2차는 6~12개월 후"),
             v("je1", "일본뇌염 1차", "사백신·생백신 공통"),
         ]),
    dict(key="g15", title="15~18개월", when="", rng=(15, 18), counted=1,
         note="DTaP 4차는 15~18개월 사이에 맞아요. 18개월에는 구강검진(18~29개월)도 챙길 수 있어요.",
         items=[
             v("dtap4", "DTaP 4차", "디프테리아·파상풍·백일해"),
         ]),
    dict(key="g2nd", title="2차 · 1차 접종 후", when="A형간염 6~12개월 후 / 일본뇌염 사백신 1개월·생백신 12개월 후",
         rng=(13, 23), counted=1,
         note="A형간염 2차는 제조사에 따라 6~18개월 간격이에요. 일본뇌염 2차는 사백신이면 1차 1개월 후, 생백신이면 1차 12개월 후예요.",
         items=[
             v("hepa2", "A형간염 2차", "1차 후 6~12개월(제조사에 따라 6~18개월)"),
             v("je2", "일본뇌염 2차", "사백신: 1차 1개월 후 / 생백신: 1차 12개월 후"),
         ]),
    dict(key="g24", title="24~35개월", when="", rng=(24, 35), counted=1,
         note="일본뇌염 3차(사백신)는 2차 접종 11개월 후, 24~35개월에 맞아요. 생백신은 이 시기의 2차로 완료돼요.",
         items=[
             v("je3", "일본뇌염 3차(사백신) 또는 2차(생백신)", "사백신: 2차 11개월 후 / 생백신: 1차 12개월 후"),
         ]),
    dict(key="g4y", title="4~6세", when="", rng=(48, 71), counted=1,
         note="4~6세에 DTaP 5차·IPV 4차·MMR 2차를 한꺼번에 챙겨요. 취학 전 접종 확인에도 딱 좋은 시기예요.",
         items=[
             v("dtap5", "DTaP 5차", "만 4~6세"),
             v("ipv4", "폴리오(IPV) 4차", "만 4~6세"),
             v("mmr2", "MMR 2차", "만 4~6세"),
         ]),
    dict(key="g6y", title="6세", when="", rng=(72, 83), counted=1,
         note="일본뇌염 4차는 만 6세에 맞아요. 초등학교 입학 전 접종 기록을 한 번 정리해 두면 좋아요.",
         items=[
             v("je4", "일본뇌염 4차(사백신)", "만 6세"),
         ]),
    dict(key="g12y", title="11~12세 이후", when="추가접종 · 지금은 안내만", rng=(132, 155), counted=0,
         note="아직 아이가 어리면 지금은 안내만 보고, 해당 시기가 되면 다시 확인해요. 아래 3개는 완료율에 넣지 않아요.",
         items=[
             v("tdap6", "Tdap 6차", "만 11~12세", counted=0),
             v("je5", "일본뇌염 5차(사백신)", "만 12세", counted=0),
             v("hpv", "HPV 1~2차", "만 12세 여아", counted=0),
         ]),
]

# 단계별 예방접종 배지: (연결 접종 id, 이동할 그룹, 안내문)
STAGE_VAX = {
    "2m": dict(ids="dtap1,ipv1,hib1,pcv1,rv1", group="g2",
               note="2개월에 함께 맞는 경우가 많아요. 1개월까지 BCG·B형간염 2차를 챙겼는지도 확인해 보세요."),
    "4m": dict(ids="dtap2,ipv2,hib2,pcv2,rv2", group="g4",
               note="1차와 같은 제품으로 맞아요. 로타는 1차에 맞은 백신으로 끝까지 접종해요."),
    "6m": dict(ids="dtap3,ipv3,hib3,pcv3,hepb3,rv3,flu", group="g6",
               note="이번 달부터 독감 접종도 시작해요. 로타 3차는 5가 백신만 해당해요."),
    "9m": dict(ids="", group="g12",
               note="이 시기 새 국가예방접종은 없어요. 다음은 12~15개월 MMR·수두·Hib 4차·PCV 4차예요."),
    "12m": dict(ids="hib4,pcv4,mmr1,var1,hepa1,je1", group="g12",
                note="12~15개월 접종이 몰려 있어요. 같은 날 여러 개를 함께 맞기도 해요."),
    "15m": dict(ids="dtap4", group="g15",
                note="DTaP 4차는 15~18개월 사이에 맞아요."),
    "18m": dict(ids="hepa2,je2", group="g2nd",
                note="A형간염 2차(1차 6~12개월 후)와 일본뇌염 2차 시기예요."),
    "24m": dict(ids="je3", group="g24",
                note="일본뇌염 3차(사백신)는 24~35개월, 2차 후 11개월에 맞아요."),
    "30m": dict(ids="je3", group="g24",
                note="아직 일본뇌염 3차 전이라면 이 시기에 챙겨요. 다음은 4세 접종이에요."),
    "36m": dict(ids="", group="g4y",
                note="다음은 4~6세 접종이에요(DTaP 5차·IPV 4차·MMR 2차)."),
    "48m": dict(ids="dtap5,ipv4,mmr2", group="g4y",
                note="4~6세에 한꺼번에 챙기는 접종이에요. 취학 전에 확인해 두면 좋아요."),
    "60m": dict(ids="je4", group="g6y",
                note="6세에 일본뇌염 4차를 맞아요. 취학 전 접종 확인에도 좋은 시기예요."),
}

VAX_BY_ID = {}
for g in VGROUPS:
    for it in g["items"]:
        it["group"] = g["key"]
        it["gwhen"] = g["when"]
        VAX_BY_ID[it["id"]] = it
TOTAL_VAX = sum(1 for it in VAX_BY_ID.values() if it["counted"])
assert TOTAL_VAX == 34, TOTAL_VAX


def tab_html(s):
    on = " on" if s["key"] == DEFAULT_STAGE else ""
    return (f'<button class="stage-tab{on}" type="button" role="tab" data-s="{s["key"]}" '
            f'aria-selected="{"true" if on else "false"}"><span class="sl">{s["label"]}</span>'
            f'<span class="sc" data-tabcount="{s["key"]}">0</span></button>')


def panel_html(st):
    total = sum(len(st["ms"][d]) for d, _, _ in DOMAINS)
    doms = ""
    for dkey, demoji, dname in DOMAINS:
        items = st["ms"][dkey]
        rows = "".join(
            f'<button class="ms" type="button" data-stage="{st["key"]}" data-d="{dkey}" data-i="{i}" aria-pressed="false">'
            f'<span class="stamp" aria-hidden="true"></span><span class="txt">{t}</span></button>'
            for i, t in enumerate(items)
        )
        doms += f"""
      <section class="domain" data-d="{dkey}">
        <h3><span class="dem">{demoji}</span>{dname}<span class="dc" data-count="{dkey}">0/{len(items)}</span></h3>
        <div class="mslist">{rows}</div>
      </section>"""

    plays = "".join(f"<li>{p}</li>" for p in st["play"])
    flags = "".join(f"<li>{f}</li>" for f in st["flags"])
    cnum, cperiod, citems, cpoint = st["check"]

    vinfo = STAGE_VAX[st["key"]]
    ids = [x for x in vinfo["ids"].split(",") if x]
    chips = "".join(
        f'<button class="vchip" type="button" data-jump-vid="{vid}" title="{VAX_BY_ID[vid]["gwhen"]}">'
        f'{VAX_BY_ID[vid]["name"]}</button>' for vid in ids
    )
    count_html = '<span class="vb-count" data-vaxcount>0/%d</span>' % len(ids) if ids else ""
    if ids:
        head = (f'<button class="vb-head" type="button" data-jump-group="{vinfo["group"]}">'
                f'<span class="vb-title">💉 이 시기 예방접종</span>{count_html}'
                f'<span class="vb-arrow">접종 탭 →</span></button>')
    else:
        head = (f'<button class="vb-head" type="button" data-jump-group="{vinfo["group"]}">'
                f'<span class="vb-title">💉 이 시기 예방접종</span>'
                f'<span class="vb-arrow">다음 접종 보기 →</span></button>')
    vaxbox = (f'<div class="vaxbox" data-vaxstage="{",".join(ids)}">{head}'
              f'<div class="vb-chips">{chips}</div>'
              f'<p class="vb-note">{vinfo["note"]}</p></div>')

    return f"""
    <section class="panel" id="p-{st['key']}" data-stage="{st['key']}" data-total="{total}" hidden>
      <div class="stage-head">
        <div class="stage-title"><span class="age">{st['label']}</span><span class="age-sub">또래 75%가 하는 것</span></div>
        <div class="stage-prog">
          <div class="bar"><i data-bar></i></div>
          <p class="ptext"><b data-done>0</b> / {total} 항목 · <span data-pct>0%</span></p>
        </div>
      </div>

      {vaxbox}

      <div class="guide">
        <div class="guide-top"><span class="gtag">건강검진 {cnum}</span><span class="gperiod">{cperiod}</span></div>
        <p class="gitems">{citems}</p>
        <p class="gpoint">{cpoint}</p>
        <a class="glink" href="https://www.nhis.or.kr/nhis/healthin/wbhaca04800m01.do" target="_blank" rel="noopener">국민건강보험 영유아 건강검진 안내 ↗</a>
      </div>

      <div class="domsum" data-domsum></div>
      {doms}

      <div class="notice">
        <h4>💡 이 시기 추천 발달 놀이</h4>
        <ul class="play">{plays}</ul>
      </div>
      <div class="notice warn">
        <h4>⚠️ 소아과 상담을 권하는 신호</h4>
        <ul class="flag">{flags}</ul>
        <p class="warn-sub">하나라도 해당되거나 <b>하던 기술을 잃었다면</b> 미루지 말고 소아과에서 발달선별검사를 받아 보세요.</p>
      </div>

      <div class="memo">
        <label for="memo-{st['key']}">📝 우리 아이 성장 메모 <span class="memo-sub">소아과에서 물어볼 것</span></label>
        <textarea id="memo-{st['key']}" data-memo="{st['key']}" rows="3" placeholder="예: 계단 오를 때 아직 한 발만 써요. 검진 때 물어봐도 될까요?"></textarea>
        <p class="memo-state" data-memostate>입력하면 자동 저장돼요</p>
      </div>

      <div class="stage-actions">
        <button class="btn-main" type="button" data-summary>체크 결과 요약 보기</button>
        <button class="btn-ghost" type="button" data-reset="{st['key']}">이 단계 체크 지우기</button>
      </div>
    </section>"""


def group_html(g):
    counted_items = [i for i in g["items"] if i["counted"]]
    count = ('<span class="vg-count" data-vgcount>0/%d</span>' % len(counted_items)) if counted_items else ""
    now = '<span class="vg-now" data-vgnow hidden>지금 시기</span>'
    note = f'<p class="vg-note">{g["note"]}</p>' if g.get("note") else ""
    rows = ""
    for it in g["items"]:
        tag = ('<span class="vtag free">무료</span>' if it["free"]
               else '<span class="vtag opt">선택·자부담</span>')
        if not it["counted"]:
            tag += ' <span class="vtag opt">이후 안내</span>'
        rows += f"""
        <div class="vitem" id="v-{it['id']}" data-vid="{it['id']}" data-done="0">
          <button class="vcheck" type="button" aria-pressed="false" aria-label="{it['name']} 접종 완료 체크"></button>
          <div class="vbody">
            <div class="vname">{it['name']}</div>
            <div class="vsub">{it['sub']}</div>
            <span class="vseason" hidden></span>
            <div class="vmeta">{tag}<label class="vdate"><span>접종일</span><input type="date" aria-label="{it['name']} 접종일"></label></div>
          </div>
        </div>"""
    whenhtml = f'<span class="vg-when">{g["when"]}</span>' if g.get("when") else ""
    cls = "vgroup future" if g["counted"] == 0 else "vgroup"
    return f"""
    <section class="{cls}" id="vg-{g['key']}" data-key="{g['key']}">
      <div class="vg-head"><h3>{g['title']}</h3>{whenhtml}{now}{count}</div>
      {note}
      <div class="vlist">{rows}
      </div>
    </section>"""


def main():
    tpl = open(TPL, encoding="utf-8").read()
    tabs = "\n".join(tab_html(s) for s in STAGES)
    panels = "".join(panel_html(s) for s in STAGES)
    groups = "".join(group_html(g) for g in VGROUPS)

    stages_js = [dict(key=s["key"], label=s["label"], months=s["months"], check=list(s["check"])) for s in STAGES]
    vax_js = [dict(id=i["id"], name=i["name"], group=i["group"], free=i["free"],
                   seasonal=i["seasonal"], counted=i["counted"]) for i in VAX_BY_ID.values()]
    vgroup_js = [dict(key=g["key"], title=g["title"], counted=g["counted"],
                      rng=list(g["rng"]), items=[i["id"] for i in g["items"]]) for g in VGROUPS]

    html = (tpl.replace("%%TABS%%", tabs)
               .replace("%%PANELS%%", panels)
               .replace("%%VGROUPS%%", groups)
               .replace("%%STAGES%%", json.dumps(stages_js, ensure_ascii=False))
               .replace("%%VACCJ%%", json.dumps(vax_js, ensure_ascii=False))
               .replace("%%VGROUPJ%%", json.dumps(vgroup_js, ensure_ascii=False))
               .replace("%%TOTALM%%", str(TOTAL_MILESTONES))
               .replace("%%TOTALV%%", str(TOTAL_VAX)))

    assert "%%" not in html, "unreplaced placeholder"
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", OUT, len(html), "chars · milestones", TOTAL_MILESTONES, "· vaccines", TOTAL_VAX)


if __name__ == "__main__":
    main()
