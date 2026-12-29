/* ==========================================================================
   2027 전세대출 이자·한도 비교 계산기 — 사이트 설정
   --------------------------------------------------------------------------
   이 파일만 수정하면 사이트에 바로 반영됩니다. (빌드 과정 없음)

   1) siteUrl — 배포 주소 (canonical · og:url · og:image · 공유 링크)
   2) paidKit — 결과 하단 AI 부수익 1분 진단기 배너 (2026-12-21 첫 배포부터 활성)
   3) coupangMidBanner — 입력 폼 바로 아래 첫 화면 상시 노출 '에디터 추천 팁' 카드
      · 본문 파스텔 톤에 녹아든 네이티브 카드 · 카드 전체가 링크
      · 쿠팡 파트너스 대가성 문구는 카드 하단 11px 회색 캡션
      · 1팀 쿠팡 파트너스 단축 링크를 받으면 url 입력 후 enabled: true 로 변경
   4) coupangBanner — 페이지 하단 배너 슬롯 (2026-12-21 라이브 활성)
   5) 계산 기준(금리표·한도·우대금리)은 app.js 상단 POLICY 객체에 정리
   ========================================================================== */

window.JEONSE_LOAN_CONFIG = {
  siteName: '2027 전세대출 이자·한도 비교 계산기',
  publisherName: '전세대출 계산기',

  /* 배포 주소 */
  siteUrl: 'https://koreansumilim.github.io/jeonse-loan-calc/',

  /* AI 부수익 1분 진단기 연결 배너 슬롯 (결과 하단 · 2026-12-21 라이브 활성) */
  paidKit: {
    enabled: true,
    badge: '전세 준비하며 같이 보기',
    title: '월 이자 줄인 김에, 나에게 맞는 AI 부수익 루트도 1분 진단',
    description: '얼굴·인스타 공개 없이 집에서 시작할 수 있는 AI 부업 유형을 6문항 1분 진단으로 확인해 보세요.',
    bullets: [],
    priceLabel: '',
    priceNote: '',
    ctaLabel: '1분 무료 진단 해보기',
    url: 'https://koreansumilim.github.io/ai-income-finder/',
    note: '무료 · 회원가입 없음 · 답변은 브라우저에만 저장',
    rel: 'noopener'
  },

  /* 쿠팡 파트너스 중간 추천 카드 (입력 폼 바로 아래 · 첫 화면 상시 노출 · 네이티브 팁 카드)
     ※ 1팀 쿠팡 파트너스 단축 링크 발급 완료(2026-12-21) — 생활더하기 5중날 투명 문풍지 1+1 세트 · 라이브 활성 */
  coupangMidBanner: {
    enabled: true,
    kicker: '💡 전세 계약 전에 같이 챙기는 것',
    title: '전세 이사 준비물, 계약 끝나고 급하게 사지 말고 미리 챙겨 두세요',
    description: '이사할 집 현관·창문에 붙이는 문풍지와 틈새 막이 — 전세 계약 후 입주 전에 미리 챙겨 두면 좋은 기본 준비물이에요.',
    ctaLabel: '전세 준비물 살펴보기',
    url: 'https://link.coupang.com/a/jD4jIQvCxg?subid=webtool',
    disclosure: '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.'
  },

  /* 쿠팡 파트너스 하단 배너 슬롯 (페이지 하단 · 2026-12-21 라이브 활성)
     ※ 송희구 『나의 첫 번째 부동산 교과서』 — 부동산·전세 기초 도서 추천 */
  coupangBanner: {
    enabled: true,
    badge: '쿠팡 파트너스',
    title: '전세 계약 전에 읽어 두면 좋은 부동산·전세 기초 책',
    description: '송희구 『나의 첫 번째 부동산 교과서』 — 전세·매매 계약 전 꼭 알아야 할 부동산 기초를 차근차근 짚어 주는 입문서',
    imageUrl: '',
    ctaLabel: '쿠팡에서 보기',
    url: 'https://link.coupang.com/a/jD4hXbBDxI?subid=webtool',
    disclosure: '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.'
  }
};
