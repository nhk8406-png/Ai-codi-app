// 스타일별 색 조합 데이터. 추천 기준은 이 파일 한 곳에서만 고쳐요.
// 각 조합: 상의(top) / 하의(bottom) / 신발(shoes) — [색 이름, 색 코드]
const STYLES = [
  {
    id: "casual",
    name: "캐주얼",
    desc: "편하고 자연스럽게",
    combos: [
      { top: ["화이트", "#f5f5f0"], bottom: ["연청", "#8fb3d9"], shoes: ["화이트", "#ffffff"] },
      { top: ["네이비", "#1f2a44"], bottom: ["베이지", "#d8c3a5"], shoes: ["브라운", "#6b4a2f"] },
      { top: ["그레이", "#9a9a9a"], bottom: ["블랙", "#1a1a1a"], shoes: ["화이트", "#ffffff"] },
    ],
  },
  {
    id: "minimal",
    name: "미니멀",
    desc: "단정하고 깔끔하게",
    combos: [
      { top: ["블랙", "#111111"], bottom: ["블랙", "#111111"], shoes: ["블랙", "#111111"] },
      { top: ["아이보리", "#efe8da"], bottom: ["차콜", "#3a3a3a"], shoes: ["블랙", "#111111"] },
      { top: ["화이트", "#f7f7f7"], bottom: ["그레이", "#8c8c8c"], shoes: ["화이트", "#ffffff"] },
    ],
  },
  {
    id: "street",
    name: "스트릿",
    desc: "과감하고 힙하게",
    combos: [
      { top: ["블랙", "#111111"], bottom: ["카고 카키", "#5b5a3a"], shoes: ["네온 그린", "#c6ff3d"] },
      { top: ["오렌지", "#ff6a1a"], bottom: ["블랙", "#111111"], shoes: ["화이트", "#ffffff"] },
      { top: ["레드", "#d7263d"], bottom: ["흑청", "#2b3242"], shoes: ["블랙", "#111111"] },
    ],
  },
  {
    id: "office",
    name: "오피스",
    desc: "믿음직하고 세련되게",
    combos: [
      { top: ["라이트 블루", "#cfe0f2"], bottom: ["네이비", "#1f2a44"], shoes: ["브라운", "#6b4a2f"] },
      { top: ["화이트", "#f7f7f7"], bottom: ["차콜", "#3a3a3a"], shoes: ["블랙", "#111111"] },
      { top: ["베이지", "#d8c3a5"], bottom: ["브라운", "#6b4a2f"], shoes: ["아이보리", "#efe8da"] },
    ],
  },
  {
    id: "date",
    name: "데이트",
    desc: "부드럽고 화사하게",
    combos: [
      { top: ["라벤더", "#b9a6e0"], bottom: ["화이트", "#f7f7f7"], shoes: ["베이지", "#d8c3a5"] },
      { top: ["핑크", "#f2a7bb"], bottom: ["연청", "#8fb3d9"], shoes: ["화이트", "#ffffff"] },
      { top: ["크림", "#f3e9cf"], bottom: ["카멜", "#b07d4b"], shoes: ["브라운", "#6b4a2f"] },
    ],
  },
  {
    id: "sporty",
    name: "스포티",
    desc: "활동적이고 가볍게",
    combos: [
      { top: ["화이트", "#f7f7f7"], bottom: ["블랙", "#111111"], shoes: ["네온 그린", "#c6ff3d"] },
      { top: ["로열 블루", "#2f55d4"], bottom: ["그레이", "#8c8c8c"], shoes: ["화이트", "#ffffff"] },
      { top: ["블랙", "#111111"], bottom: ["블랙", "#111111"], shoes: ["레드", "#d7263d"] },
    ],
  },
];
