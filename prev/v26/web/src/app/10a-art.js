  // ---------------------------------------------------------------- 0.7 artwork (SVG, drawn as code)
  //
  // Module illustrations, rank badges and section icons live in web/assets/illustrations/ and are
  // inlined by the build. Every image is decorative next to its text, so alt text is empty.

  const ART = {
    module: [
      '@@WOW:datauri:image/svg+xml:assets/illustrations/m1.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/m2.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/m3.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/m4.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/m5.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/m6.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/m7.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/m8.svg@@',
    ],
    rank: [
      '@@WOW:datauri:image/svg+xml:assets/illustrations/rank-0.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/rank-1.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/rank-2.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/rank-3.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/rank-4.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/rank-5.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/rank-6.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/rank-7.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/rank-8.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/rank-9.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/rank-10.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/rank-11.svg@@',
      '@@WOW:datauri:image/svg+xml:assets/illustrations/rank-12.svg@@',
    ],
    icon: {
      review: '@@WOW:datauri:image/svg+xml:assets/illustrations/icon-review.svg@@',
      daily: '@@WOW:datauri:image/svg+xml:assets/illustrations/icon-daily.svg@@',
      train: '@@WOW:datauri:image/svg+xml:assets/illustrations/icon-train.svg@@',
      cases: '@@WOW:datauri:image/svg+xml:assets/illustrations/icon-cases.svg@@',
      glossary: '@@WOW:datauri:image/svg+xml:assets/illustrations/icon-glossary.svg@@',
      exam: '@@WOW:datauri:image/svg+xml:assets/illustrations/icon-exam.svg@@',
      theory: '@@WOW:datauri:image/svg+xml:assets/illustrations/icon-theory.svg@@',
      control: '@@WOW:datauri:image/svg+xml:assets/illustrations/icon-control.svg@@',
      chess: '@@WOW:datauri:image/svg+xml:assets/illustrations/icon-chess.svg@@',
      cards: '@@WOW:datauri:image/svg+xml:assets/illustrations/icon-cards.svg@@',
      streak: '@@WOW:datauri:image/svg+xml:assets/illustrations/icon-streak.svg@@',
      xp: '@@WOW:datauri:image/svg+xml:assets/illustrations/icon-xp.svg@@',
    },
  };
  const MODULE_COLORS = ['#3D8BFF', '#1FC3B2', '#8C6BFF', '#FF9F1C', '#FF5D8F', '#3CCB6E', '#39B6FF', '#FF7043'];

  function artIcon(name,cls='ico') {return uxImg(name,cls);}
  function rankBadge(cls='rank-badge') {const ids=['01_soldat','02_senior_soldat','03_junior_sergeant','04_sergeant','05_senior_sergeant','06_chief_sergeant','07_staff_sergeant','08_master_sergeant','09_senior_master_sergeant','10_chief_master_sergeant','11_junior_lieutenant','12_lieutenant','13_senior_lieutenant','14_captain','15_major'];return uxImg('rank_'+ids[Math.min(14,Math.max(0,rankIndex()))],cls);}
  function moduleArt(m) {return UX_ART['module_'+String(m+1).padStart(2,'0')];}
