/* ==========================================================================
   2027 전세대출 이자·한도 비교 계산기 — 계산 로직 + UI
   --------------------------------------------------------------------------
   기준일: 2026-12-21
   - 국토교통부 고시 변동금리 (주택도시기금 버팀목 계열, 2026.10.19~2027.09.30 적용분)
     · 일반 버팀목 2.5~3.5% · 청년전용 2.2~3.3% · 신혼부부전용 1.9~3.3%
     · 신생아 특례 버팀목 1.3~4.3% (고시 2026.11.26 개정분)
     · 지방(서울·인천·경기 외) 소재 주택은 기본금리 −0.2%p
   - 순자산 기준: 2027.1.1. 이후 신규 접수분부터 전월세자금 3억 7,400만원
     (주택도시기금 공지 2026.12.15., 2026.12.31.까지 접수분은 3억 4,500만원)
   - 한도(2025.6.27. 대책 이후 계약분): 일반 수도권 1.2억·지방 8천(70%),
     신혼·2자녀 이상 수도권 2.5억·지방 1.6억(80%), 청년 1.5억(만 25세 미만
     단독세대주 1.2억, 80%), 신생아 특례 2.4억(80%)
   - 우대금리 합계 상한 0.5%p(다자녀 0.7%p, 수급·차상위·한부모 1.0%p),
     최종금리 하한 연 1.0%
   ※ 모든 금액 단위는 만원(원화 표기 시 ×10,000)입니다.
   ========================================================================== */
(function () {
  'use strict';

  var CFG = window.JEONSE_LOAN_CONFIG || {};

  var POLICY = {
    standardDate: '2026-12-21',
    netAssetLimit: 37400,       // 만원 (2027.1.1. 이후 신규 접수분 · 전월세자금)
    netAssetLimit2026: 34500,
    localRateCut: 0.2,          // 지방 소재 주택 기본금리 인하
    minRate: 1.0,               // 최종금리 하한
    discountCap: 1.0,           // 입력 상한(수급·한부모 1.0%p 예외 반영)
    standardDisclosure: '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.',

    incomeBands: [2000, 4000, 6000, 7500],

    products: {
      newborn: {
        key: 'newborn',
        name: '신생아 특례 버팀목',
        short: '신생아 특례',
        incomeBands: [2000, 4000, 6000, 7500, 10000, 13000, 15000, 17000, 20000],
        depositCols: [5000, 10000, 15000, Infinity],
        rates: [
          [1.30, 1.40, 1.50, 1.60],
          [1.60, 1.70, 1.80, 1.90],
          [1.90, 2.00, 2.10, 2.20],
          [2.20, 2.30, 2.40, 2.50],
          [2.55, 2.65, 2.75, 2.85],
          [2.90, 3.00, 3.10, 3.20],
          [3.25, 3.35, 3.45, 3.55],
          [3.60, 3.70, 3.80, 3.90],
          [4.00, 4.10, 4.20, 4.30]
        ],
        limit: { metro: 24000, local: 24000 },
        ratio: 0.80,
        depositCap: { metro: 50000, local: 40000 }
      },
      newlywed: {
        key: 'newlywed',
        name: '신혼부부전용 전세자금',
        short: '신혼부부전용',
        incomeBands: [2000, 4000, 6000, 7500],
        depositCols: [5000, 10000, 15000, Infinity],
        rates: [
          [1.9, 2.0, 2.1, 2.2],
          [2.2, 2.3, 2.4, 2.5],
          [2.6, 2.7, 2.8, 2.9],
          [3.0, 3.1, 3.2, 3.3]
        ],
        limit: { metro: 25000, local: 16000 },
        ratio: 0.80,
        depositCap: { metro: 40000, local: 30000 }
      },
      youth: {
        key: 'youth',
        name: '청년전용 버팀목',
        short: '청년전용',
        incomeBands: [2000, 4000, 6000, 7500],
        depositCols: [Infinity],
        rates: [
          [2.2],
          [2.5],
          [2.9],
          [3.3]
        ],
        limit: { metro: 15000, local: 15000 },
        limitUnder25: 12000,
        ratio: 0.80,
        depositCap: { metro: 30000, local: 30000 }
      },
      general: {
        key: 'general',
        name: '일반 버팀목',
        short: '일반 버팀목',
        incomeBands: [2000, 4000, 6000, 7500],
        depositCols: [5000, 10000, Infinity],
        rates: [
          [2.5, 2.6, 2.7],
          [2.7, 2.8, 2.9],
          [3.0, 3.1, 3.2],
          [3.3, 3.4, 3.5]
        ],
        limit: { metro: 12000, local: 8000 },
        limitEnhanced: { metro: 25000, local: 16000 },
        ratio: 0.70,
        ratioEnhanced: 0.80,
        depositCap: { metro: 30000, local: 20000 },
        depositCapEnhanced: { metro: 40000, local: 30000 }
      }
    },
    productOrder: ['newborn', 'newlywed', 'youth', 'general']
  };

  /* ------------------------------------------------------------------ *
   *  유틸
   * ------------------------------------------------------------------ */
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  function numOf(v) {
    var n = Number(String(v == null ? '' : v).replace(/[^0-9.\-]/g, ''));
    return isFinite(n) ? n : 0;
  }
  function clamp(v, min, max) {
    v = Number(v);
    if (!isFinite(v)) return min;
    return Math.max(min, Math.min(max, v));
  }
  function round2(x) { return Math.round((Number(x) + Number.EPSILON) * 100) / 100; }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function fmtWon(n) { return Math.round(Number(n) || 0).toLocaleString('ko-KR') + '원'; }
  function fmtMan(n) {
    // 만원 단위 금액을 한국어 읽기 편한 표기로 (예: 24000 → 2억 4,000만원)
    n = Math.round(Number(n) || 0);
    var eok = Math.floor(n / 10000);
    var man = n % 10000;
    if (eok > 0 && man > 0) return eok + '억 ' + man.toLocaleString('ko-KR') + '만원';
    if (eok > 0) return eok + '억원';
    return man.toLocaleString('ko-KR') + '만원';
  }
  function fmtManShort(n) {
    n = Math.round(Number(n) || 0);
    return n.toLocaleString('ko-KR') + '만원';
  }
  function pctStr(x) { return (Math.round(x * 100) / 100).toFixed(2).replace(/\.?0+$/, '') + '%'; }

  /* ------------------------------------------------------------------ *
   *  순수 계산 로직
   * ------------------------------------------------------------------ */
  function normalize(raw) {
    raw = raw || {};
    return {
      deposit: Math.max(0, numOf(raw.deposit)),
      income: Math.max(0, numOf(raw.income)),
      region: raw.region === 'local' ? 'local' : 'metro',
      age: Math.round(clamp(numOf(raw.age), 19, 99)),
      children: Math.round(clamp(numOf(raw.children), 0, 10)),
      netAsset: Math.max(0, numOf(raw.netAsset)),
      isNewborn: !!raw.isNewborn,
      isNewlywed: !!raw.isNewlywed,
      isDual: !!raw.isDual,
      discount: clamp(numOf(raw.discount), 0, POLICY.discountCap),
      marketRate: clamp(numOf(raw.marketRate), 0, 15)
    };
  }

  function bandIndex(value, bands) {
    for (var i = 0; i < bands.length; i++) {
      if (value <= bands[i]) return i;
    }
    return -1;
  }

  function interest(loanMan, ratePct) {
    // loanMan 단위: 만원 → 원
    var loanWon = loanMan * 10000;
    var annual = Math.round(loanWon * ratePct / 100);
    var monthly = Math.round(loanWon * ratePct / 100 / 12);
    return { annual: annual, monthly: monthly };
  }

  function evaluateProduct(key, inp) {
    var P = POLICY.products[key];
    var isLocal = inp.region === 'local';
    var reasons = [];
    var eligible = true;
    var info = {};

    if (inp.netAsset > POLICY.netAssetLimit) {
      eligible = false;
      reasons.push('순자산 기준 초과 (3억 7,400만원 이하)');
    }

    if (key === 'newborn') {
      var nbIncomeLimit = inp.isDual ? 20000 : 13000;
      if (!inp.isNewborn) { eligible = false; reasons.push('최근 2년 내 출산·입양 아님'); }
      if (inp.income > nbIncomeLimit) { eligible = false; reasons.push('소득 기준 초과 (' + fmtManShort(nbIncomeLimit) + ' 이하' + (inp.isDual ? ' · 맞벌이' : '') + ')'); }
      var nbCap = P.depositCap[inp.region];
      if (inp.deposit > nbCap) { eligible = false; reasons.push('보증금 상한 초과 (' + (isLocal ? '지방' : '수도권') + ' ' + fmtManShort(nbCap) + ' 이하)'); }
      info.incomeLimit = nbIncomeLimit;
      info.depositCap = nbCap;
      info.discountNote = inp.isDual && inp.income > 13000 ? '맞벌이는 부부 각자 1.3억원 이하 조건도 함께 충족해야 해요.' : '';
      info.extraNote = '특례금리 4년(추가 출산 1명당 +4년, 최장 12년) · 중복대출 불가';
    } else if (key === 'newlywed') {
      if (!inp.isNewlywed) { eligible = false; reasons.push('신혼부부 요건 아님 (혼인 7년 이내·결혼 예정)'); }
      if (inp.income > 7500) {
        eligible = false;
        reasons.push('합산 소득 7,500만원 초과 (신청인 본인 5,000만원 이하·본인 임차인이면 예외 신청 가능, +0.3%p)');
      }
      var nwCap = P.depositCap[inp.region];
      if (inp.deposit > nwCap) { eligible = false; reasons.push('보증금 상한 초과 (' + (isLocal ? '지방' : '수도권') + ' ' + fmtManShort(nwCap) + ' 이하)'); }
      info.incomeLimit = 7500;
      info.depositCap = nwCap;
      info.extraNote = 'HF 전세자금보증 한도는 2억 2,200만원일 수 있어요.';
    } else if (key === 'youth') {
      if (inp.age < 19 || inp.age > 34) { eligible = false; reasons.push('만 19~34세 아님'); }
      var yIncomeLimit = inp.isNewlywed ? 7500 : (inp.children >= 2 ? 6000 : 5000);
      if (inp.income > yIncomeLimit) { eligible = false; reasons.push('소득 기준 초과 (' + fmtManShort(yIncomeLimit) + ' 이하)'); }
      if (inp.deposit > 30000) { eligible = false; reasons.push('보증금 상한 초과 (3억원 이하)'); }
      info.incomeLimit = yIncomeLimit;
      info.depositCap = 30000;
      info.limit = (inp.age < 25 && !inp.isNewlywed) ? P.limitUnder25 : P.limit.metro;
      info.extraNote = (inp.age < 25 && !inp.isNewlywed) ? '만 25세 미만 단독세대주 한도 1억 2,000만원 적용(전용 60㎡ 이하).' : '병역 이행 등 요건 충족 시 최대 만 39세까지 가능.';
    } else if (key === 'general') {
      var enhanced = inp.isNewlywed || inp.children >= 2;
      var gIncomeLimit = inp.isNewlywed ? 7500 : (inp.children >= 2 ? 6000 : 5000);
      if (inp.income > gIncomeLimit) { eligible = false; reasons.push('소득 기준 초과 (' + fmtManShort(gIncomeLimit) + ' 이하' + (enhanced ? ' · 신혼·2자녀 이상 완화' : '') + ')'); }
      var gCap = enhanced ? P.depositCapEnhanced[inp.region] : P.depositCap[inp.region];
      if (inp.deposit > gCap) { eligible = false; reasons.push('보증금 상한 초과 (' + (isLocal ? '지방' : '수도권') + ' ' + fmtManShort(gCap) + ' 이하)'); }
      info.incomeLimit = gIncomeLimit;
      info.depositCap = gCap;
      info.enhanced = enhanced;
      info.limit = enhanced ? P.limitEnhanced[inp.region] : P.limit[inp.region];
      info.ratio = enhanced ? P.ratioEnhanced : P.ratio;
      info.extraNote = enhanced ? '신혼·2자녀 이상 가구 완화 한도·비율 적용.' : '';
    }

    if (!eligible) {
      return {
        key: key, name: P.name, short: P.short, eligible: false, reasons: reasons,
        loan: 0, rate: 0, monthly: 0, annual: 0, baseRate: 0, rowIndex: -1, colIndex: -1
      };
    }

    var colIdx = bandIndex(inp.deposit, P.depositCols);
    var rowIdx = bandIndex(inp.income, P.incomeBands);
    if (rowIdx < 0) {
      return {
        key: key, name: P.name, short: P.short, eligible: false,
        reasons: ['소득 구간 초과'], loan: 0, rate: 0, monthly: 0, annual: 0, baseRate: 0, rowIndex: -1, colIndex: -1
      };
    }
    if (colIdx < 0) colIdx = P.depositCols.length - 1;

    var baseRate = P.rates[rowIdx][colIdx];
    var limit = info.limit != null ? info.limit : P.limit[inp.region];
    var ratio = info.ratio != null ? info.ratio : P.ratio;
    var loan = Math.max(0, Math.min(limit, Math.floor(inp.deposit * ratio + 1e-9)));
    var rate = baseRate - (isLocal ? POLICY.localRateCut : 0) - inp.discount;
    if (rate < POLICY.minRate) rate = POLICY.minRate;
    rate = round2(rate);

    var it = interest(loan, rate);
    var marketIt = interest(loan, inp.marketRate);

    return {
      key: key, name: P.name, short: P.short, eligible: true, reasons: [],
      loan: loan, limit: limit, ratio: ratio, rate: rate, baseRate: baseRate,
      localCut: isLocal ? POLICY.localRateCut : 0, discount: inp.discount,
      monthly: it.monthly, annual: it.annual,
      marketMonthly: marketIt.monthly, marketAnnual: marketIt.annual,
      savingsMonthly: marketIt.monthly - it.monthly, savingsAnnual: marketIt.annual - it.annual,
      selfFunds: Math.max(0, inp.deposit - loan),
      rowIndex: rowIdx, colIndex: colIdx,
      extraNote: info.extraNote || '', discountNote: info.discountNote || '',
      depositCap: info.depositCap, incomeLimit: info.incomeLimit,
      special4y: key === 'newborn' ? it.monthly * 48 : null
    };
  }

  function evaluateAll(raw) {
    var inp = normalize(raw);
    var list = POLICY.productOrder.map(function (key) { return evaluateProduct(key, inp); });
    var eligible = list.filter(function (p) { return p.eligible && p.loan > 0; });
    eligible.sort(function (a, b) {
      if (a.rate !== b.rate) return a.rate - b.rate;
      if (b.loan !== a.loan) return b.loan - a.loan;
      return a.monthly - b.monthly;
    });
    return { input: inp, products: list, best: eligible.length ? eligible[0] : null, eligibleCount: eligible.length };
  }

  /* ------------------------------------------------------------------ *
   *  DOM
   * ------------------------------------------------------------------ */
  function readForm() {
    var regionEl = document.querySelector('input[name="region"]:checked');
    return {
      deposit: $('#deposit') ? $('#deposit').value : 0,
      income: $('#income') ? $('#income').value : 0,
      region: regionEl ? regionEl.value : 'metro',
      age: $('#age') ? $('#age').value : 30,
      children: $('#children') ? $('#children').value : 0,
      netAsset: $('#net-asset') ? $('#net-asset').value : 0,
      isNewborn: $('#is-newborn') ? $('#is-newborn').checked : false,
      isNewlywed: $('#is-newlywed') ? $('#is-newlywed').checked : false,
      isDual: $('#is-dual') ? $('#is-dual').checked : false,
      discount: $('#discount') ? $('#discount').value : 0,
      marketRate: $('#market-rate') ? $('#market-rate').value : 4.5
    };
  }

  function lastResult() { return evaluateAll(readForm()); }

  function setText(sel, text) { var el = $(sel); if (el) el.textContent = text; }

  function renderProducts(res) {
    var host = $('#product-list');
    if (!host) return;
    var order = res.products;
    host.innerHTML = order.map(function (p) {
      var statusClass = p.eligible ? 'is-ok' : 'is-no';
      var statusLabel = p.eligible ? (p.loan > 0 ? '신청 가능' : '보증금 부족') : '대상 아님';
      var body;
      if (p.eligible) {
        body =
          '<div class="prod-metrics">' +
            '<div><span>적용 금리</span><strong>' + pctStr(p.rate) + '</strong></div>' +
            '<div><span>대출 가능액</span><strong>' + esc(fmtMan(p.loan)) + '</strong></div>' +
            '<div><span>월 이자</span><strong>' + esc(fmtWon(p.monthly)) + '</strong></div>' +
          '</div>' +
          '<p class="prod-note">기본 ' + pctStr(p.baseRate) + (p.localCut ? ' − 지방 ' + p.localCut + '%p' : '') + (p.discount ? ' − 우대 ' + pctStr(p.discount) : '') +
            ' · 한도 ' + esc(fmtMan(p.limit)) + ' · 보증금 ' + Math.round(p.ratio * 100) + '%' +
            (p.extraNote ? ' · ' + esc(p.extraNote) : '') + '</p>' +
          '<p class="prod-save">시중은행 ' + pctStr(res.input.marketRate) + ' 대비 월 <strong>' + esc(fmtWon(Math.max(0, p.savingsMonthly))) + '</strong> 절감</p>';
      } else {
        body = '<ul class="prod-reasons">' + p.reasons.map(function (r) { return '<li>' + esc(r) + '</li>'; }).join('') + '</ul>' +
          '<p class="prod-save muted">' + (p.discountNote ? esc(p.discountNote) : '') + '</p>';
      }
      return '<article class="prod-item ' + statusClass + '" data-product="' + p.key + '" data-eligible="' + (p.eligible ? 'true' : 'false') + '">' +
        '<div class="prod-head"><h4>' + esc(p.name) + '</h4><span class="prod-status">' + statusLabel + '</span></div>' +
        body + '</article>';
    }).join('');
  }

  function highlightTables(res) {
    $all('.rate-table tr.row-base').forEach(function (tr) { tr.classList.remove('row-base'); });
    $all('.rate-table td.cell-hit').forEach(function (td) { td.classList.remove('cell-hit'); });
    res.products.forEach(function (p) {
      if (!p.eligible || p.rowIndex < 0) return;
      var sel = 'tr[data-row="' + p.key + '-' + p.rowIndex + '"]';
      var tr = document.querySelector(sel);
      if (!tr) return;
      tr.classList.add('row-base');
      if (p.key === 'youth') return;
      var cells = tr.querySelectorAll('td');
      var cell = cells[p.colIndex];
      if (cell) cell.classList.add('cell-hit');
    });
  }

  function render() {
    var raw = readForm();
    var res = evaluateAll(raw);
    var b = res.best;
    var sym = res.input.marketRate;

    if (b) {
      setText('#best-name', b.name);
      setText('#best-badge', '최저 금리 · ' + pctStr(b.rate));
      setText('#best-rate', pctStr(b.rate));
      setText('#best-loan', fmtMan(b.loan));
      setText('#best-monthly', fmtWon(b.monthly));
      var sub = $('#result-sub');
      if (sub) {
        sub.innerHTML = '자격을 충족한 상품 <strong>' + res.eligibleCount + '개</strong> 중 가장 낮은 금리예요. 자기자금은 <strong>' + esc(fmtMan(b.selfFunds)) + '</strong>, 시중은행(' + pctStr(sym) + ')보다 월 <strong>' + esc(fmtWon(Math.max(0, b.savingsMonthly))) + '</strong> 아껴요.';
      }
      var rows = [
        ['임차보증금', fmtMan(res.input.deposit)],
        ['대출 한도 (호당 ' + fmtMan(b.limit) + ' · 보증금 ' + Math.round(b.ratio * 100) + '%)', fmtMan(b.loan)],
        ['자기자금 (보증금 − 대출)', fmtMan(b.selfFunds)],
        ['기본금리' + (b.localCut ? ' (지방 −' + b.localCut + '%p)' : ''), pctStr(b.baseRate) + (b.localCut ? ' → ' + pctStr(b.baseRate - b.localCut) : '')],
        ['우대금리' + (b.discount ? ' (−' + pctStr(b.discount) + ')' : ''), pctStr(b.discount)],
        ['최종 적용 금리(연)', pctStr(b.rate)],
        ['월 이자 (만기일시상환 기준)', fmtWon(b.monthly)],
        ['연 이자', fmtWon(b.annual)],
        ['시중은행 ' + pctStr(sym) + ' 월 이자', fmtWon(b.marketMonthly)],
        ['월 절감액', fmtWon(Math.max(0, b.savingsMonthly))]
      ];
      if (b.key === 'newborn') rows.push(['특례금리 4년 이자 합계(참고)', fmtWon(b.special4y)]);
      var bd = $('#breakdown');
      if (bd) {
        bd.innerHTML = rows.map(function (row) {
          return '<div class="bd-row"><dt>' + esc(row[0]) + '</dt><dd>' + esc(row[1]) + '</dd></div>';
        }).join('');
      }
      setText('#result-note', '금리는 국토교통부 고시 변동금리(2026.10.19~2027.09.30 적용분)예요. 실제 한도·금리는 수탁은행의 소득·자산·보증 심사에 따라 달라질 수 있어요.');
      var foot = $('#product-foot');
      if (foot) foot.textContent = '자격 충족 상품 중 최저 금리: ' + b.name + ' ' + pctStr(b.rate) + ' — 시중은행 ' + pctStr(sym) + ' 기준 월 ' + fmtWon(Math.max(0, b.savingsMonthly)) + ' 절감.';
    } else {
      setText('#best-name', '대상 상품 없음');
      setText('#best-badge', '조건 확인 필요');
      setText('#best-rate', '—');
      setText('#best-loan', '—');
      setText('#best-monthly', '—');
      var sub2 = $('#result-sub');
      if (sub2) sub2.textContent = '입력한 조건으로는 신청 가능한 상품이 없어요. 소득·보증금·순자산·가구 유형을 조정해 보세요.';
      var bd2 = $('#breakdown');
      if (bd2) bd2.innerHTML = '';
      var foot2 = $('#product-foot');
      if (foot2) foot2.textContent = '각 상품 카드의 "대상 아님" 사유를 확인해 보세요.';
    }
    renderProducts(res);
    highlightTables(res);
  }

  /* 공유 링크 */
  function setUrlQuery() {
    if (!history.replaceState) return;
    var raw = readForm();
    var n = normalize(raw);
    var q = [
      'd=' + Math.round(n.deposit),
      'i=' + Math.round(n.income),
      'r=' + n.region,
      'age=' + n.age,
      'ch=' + n.children,
      'na=' + Math.round(n.netAsset),
      'nb=' + (n.isNewborn ? 1 : 0),
      'nw=' + (n.isNewlywed ? 1 : 0),
      'dual=' + (n.isDual ? 1 : 0),
      'disc=' + n.discount,
      'mr=' + n.marketRate
    ].join('&');
    try { history.replaceState(null, '', '?' + q + location.hash); } catch (e) { /* ignore */ }
  }

  function applyQuery() {
    var p = new URLSearchParams(location.search);
    if (!p.toString()) return;
    if (p.has('d') && $('#deposit')) $('#deposit').value = p.get('d');
    if (p.has('i') && $('#income')) $('#income').value = p.get('i');
    if (p.has('r')) {
      var reg = document.querySelector('input[name="region"][value="' + (p.get('r') === 'local' ? 'local' : 'metro') + '"]');
      if (reg) reg.checked = true;
    }
    if (p.has('age') && $('#age')) $('#age').value = p.get('age');
    if (p.has('ch') && $('#children')) $('#children').value = p.get('ch');
    if (p.has('na') && $('#net-asset')) $('#net-asset').value = p.get('na');
    if (p.has('nb') && $('#is-newborn')) $('#is-newborn').checked = p.get('nb') === '1';
    if (p.has('nw') && $('#is-newlywed')) $('#is-newlywed').checked = p.get('nw') === '1';
    if (p.has('dual') && $('#is-dual')) $('#is-dual').checked = p.get('dual') === '1';
    if (p.has('disc') && $('#discount')) $('#discount').value = p.get('disc');
    if (p.has('mr') && $('#market-rate')) $('#market-rate').value = p.get('mr');
  }

  function resetForm() {
    if ($('#deposit')) $('#deposit').value = 30000;
    if ($('#income')) $('#income').value = 5000;
    var metro = document.querySelector('input[name="region"][value="metro"]');
    if (metro) metro.checked = true;
    if ($('#age')) $('#age').value = 30;
    if ($('#children')) $('#children').value = 1;
    if ($('#net-asset')) $('#net-asset').value = 20000;
    if ($('#is-newborn')) $('#is-newborn').checked = false;
    if ($('#is-newlywed')) $('#is-newlywed').checked = true;
    if ($('#is-dual')) $('#is-dual').checked = false;
    if ($('#discount')) $('#discount').value = 0;
    if ($('#market-rate')) $('#market-rate').value = 4.5;
    render();
    setUrlQuery();
  }

  function toast(msg) {
    var el = $('#toast');
    if (!el) return;
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { el.hidden = true; }, 2200);
  }

  function copyText(text, done) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { toast(done); }, function () { fallbackCopy(text, done); });
    } else { fallbackCopy(text, done); }
  }
  function fallbackCopy(text, done) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', '');
      ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      document.execCommand('copy'); document.body.removeChild(ta);
      toast(done);
    } catch (e) { toast('복사에 실패했어요. 직접 선택해 복사해 주세요.'); }
  }

  function summaryText() {
    var res = lastResult();
    var b = res.best;
    var lines = ['2027 전세대출 비교 — 전세대출 계산기'];
    lines.push('보증금 ' + fmtMan(res.input.deposit) + ' · 소득 ' + fmtMan(res.input.income) + ' · ' + (res.input.region === 'local' ? '지방' : '수도권'));
    if (!b) { lines.push('신청 가능한 상품이 없습니다.'); return lines.join('\n'); }
    lines.push('최저 금리: ' + b.name + ' ' + pctStr(b.rate));
    lines.push('대출 ' + fmtMan(b.loan) + ' · 월 이자 ' + fmtWon(b.monthly) + ' · 연 이자 ' + fmtWon(b.annual));
    lines.push('시중은행 ' + pctStr(res.input.marketRate) + ' 대비 월 ' + fmtWon(Math.max(0, b.savingsMonthly)) + ' 절감');
    return lines.join('\n');
  }

  /* 배너 슬롯 렌더 */
  function renderSlots() {
    var kit = CFG.paidKit || {};
    var kitSlot = document.getElementById('paid-kit-slot');
    if (kitSlot) {
      if (kit.enabled && kit.url) {
        kitSlot.hidden = false;
        kitSlot.setAttribute('data-slot-state', 'active');
        var bullets = Array.isArray(kit.bullets) && kit.bullets.length
          ? '<ul class="promo-bullets">' + kit.bullets.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' : '';
        kitSlot.innerHTML =
          '<aside class="promo-card promo-kit" id="paid-kit-card" aria-label="' + esc(kit.title || '연결 배너') + '">' +
            '<div class="promo-body">' +
              '<span class="promo-badge">' + esc(kit.badge || '추천') + '</span>' +
              '<h3 class="promo-title">' + esc(kit.title || '') + '</h3>' +
              '<p class="promo-desc">' + esc(kit.description || '') + '</p>' + bullets +
              (kit.note ? '<p class="promo-note">' + esc(kit.note) + '</p>' : '') +
            '</div>' +
            '<div class="promo-action">' +
              (kit.priceLabel ? '<p class="promo-price"><span>' + esc(kit.priceLabel) + '</span></p>' : '') +
              (kit.priceNote ? '<p class="promo-price-note">' + esc(kit.priceNote) + '</p>' : '') +
              '<a class="btn btn-primary" id="paid-kit-cta" href="' + esc(kit.url) + '" target="_blank" rel="' + esc(kit.rel || 'noopener') + '">' + esc(kit.ctaLabel || '보러 가기') + '</a>' +
            '</div>' +
          '</aside>';
      } else {
        kitSlot.hidden = true; kitSlot.setAttribute('data-slot-state', 'off'); kitSlot.innerHTML = '';
      }
    }

    var cp = CFG.coupangBanner || {};
    var cpSlot = document.getElementById('coupang-banner-slot');
    if (cpSlot) {
      if (cp.enabled && cp.url) {
        cpSlot.hidden = false; cpSlot.setAttribute('data-slot-state', 'active');
        cpSlot.innerHTML =
          '<aside class="promo-card promo-coupang" id="coupang-banner" aria-label="' + esc(cp.title || '쿠팡 파트너스 배너') + '">' +
            (cp.imageUrl ? '<img class="promo-image" src="' + esc(cp.imageUrl) + '" alt="" loading="lazy">' : '') +
            '<div class="promo-body">' +
              '<span class="promo-badge promo-badge-coupang">' + esc(cp.badge || '쿠팡 파트너스') + '</span>' +
              '<h3 class="promo-title">' + esc(cp.title || '') + '</h3>' +
              '<p class="promo-desc">' + esc(cp.description || '') + '</p>' +
              '<p class="promo-disclosure" id="coupang-disclosure">' + esc(cp.disclosure || '') + '</p>' +
            '</div>' +
            '<div class="promo-action"><a class="btn btn-primary" id="coupang-cta" href="' + esc(cp.url) + '" target="_blank" rel="noopener sponsored" data-goatcounter-click="coupang:jeonse-loan-calc-bottom">' + esc(cp.ctaLabel || '보러 가기') + '</a></div>' +
          '</aside>';
      } else {
        cpSlot.hidden = true; cpSlot.setAttribute('data-slot-state', 'off'); cpSlot.innerHTML = '';
      }
    }

    var cm = CFG.coupangMidBanner || {};
    var cmSlot = document.getElementById('coupang-mid-slot');
    if (cmSlot) {
      if (cm.enabled && cm.url) {
        cmSlot.hidden = false; cmSlot.setAttribute('data-slot-state', 'active');
        cmSlot.innerHTML =
          '<a class="tip-pick" id="coupang-mid-card" href="' + esc(cm.url) + '" target="_blank" rel="noopener sponsored" data-goatcounter-click="coupang:jeonse-loan-calc-mid">' +
            (cm.kicker ? '<span class="tip-pick-kicker">' + esc(cm.kicker) + '</span>' : '') +
            '<span class="tip-pick-title">' + esc(cm.title || '') + '</span>' +
            '<span class="tip-pick-desc">' + esc(cm.description || '') + '</span>' +
            '<span class="tip-pick-more" id="coupang-mid-cta">' + esc(cm.ctaLabel || '자세히 보기') + ' <span aria-hidden="true">→</span></span>' +
            '<span class="tip-pick-foot"><span class="tip-pick-partner">쿠팡 파트너스</span><span id="coupang-mid-disclosure">' + esc(cm.disclosure || '') + '</span></span>' +
          '</a>';
      } else {
        cmSlot.hidden = true; cmSlot.setAttribute('data-slot-state', 'off'); cmSlot.innerHTML = '';
      }
    }
  }

  function init() {
    if (!$('#calc-form')) return;
    applyQuery();

    var form = $('#calc-form');
    form.addEventListener('submit', function (e) { e.preventDefault(); render(); setUrlQuery(); });
    form.addEventListener('input', function () { render(); setUrlQuery(); });
    form.addEventListener('change', function () { render(); setUrlQuery(); });

    var reset = $('#calc-reset');
    if (reset) reset.addEventListener('click', resetForm);

    $all('.chip[data-deposit]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var el = $('#deposit');
        if (el) { el.value = btn.getAttribute('data-deposit'); render(); setUrlQuery(); }
      });
    });

    var copyBtn = $('#copy-result');
    if (copyBtn) copyBtn.addEventListener('click', function () { copyText(summaryText(), '결과를 복사했어요.'); });
    var linkBtn = $('#copy-link');
    if (linkBtn) linkBtn.addEventListener('click', function () { copyText(location.href.split('#')[0] + location.search, '링크를 복사했어요.'); });

    renderSlots();
    render();
  }

  window.JeonseLoanCalc = {
    POLICY: POLICY,
    normalize: normalize,
    evaluateProduct: evaluateProduct,
    evaluateAll: evaluateAll,
    fmtWon: fmtWon
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
