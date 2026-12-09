// 첫 화면 동작: 스타일 카드 고르기 → 버튼 누르면 색 조합 표 보여 주기
const grid = document.getElementById("style-grid");
const button = document.getElementById("recommend-btn");
const result = document.getElementById("result");
const body = document.getElementById("combo-body");

let selected = null;

// 스타일 카드 그리기
STYLES.forEach((style) => {
  const card = document.createElement("button");
  card.type = "button";
  card.className = "style-card";
  card.setAttribute("aria-pressed", "false");
  card.innerHTML = `<span class="name">${style.name}</span><span class="desc">${style.desc}</span>`;
  card.addEventListener("click", () => {
    selected = style;
    grid.querySelectorAll(".style-card").forEach((c) => c.setAttribute("aria-pressed", "false"));
    card.setAttribute("aria-pressed", "true");
    button.disabled = false;
    button.textContent = `${style.name} 색 조합 보기`;
    result.hidden = true; // 스타일을 바꾸면 이전 결과는 숨겨요
  });
  grid.appendChild(card);
});

// 색 한 칸 만들기
function cell([label, hex]) {
  return `<td><span class="swatch" style="background:${hex}"></span>${label}</td>`;
}

// 버튼 누르면 표 채우기
button.addEventListener("click", () => {
  if (!selected) return;
  body.innerHTML = selected.combos
    .map((c, i) => `<tr><td>${i + 1}</td>${cell(c.top)}${cell(c.bottom)}${cell(c.shoes)}</tr>`)
    .join("");
  result.hidden = false;
  result.scrollIntoView({ behavior: "smooth", block: "start" });
});
