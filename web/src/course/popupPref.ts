// 축제 팝업 "오늘 하루 보지 않기"(팀 시안 popup.html과 같은 localStorage 키). 장소 찾기 첫 로딩에 쓰이므로 가볍게 따로 둔다.
export const HIDE_KEY = 'hideGunsanMultiPopup';

export function hiddenToday(): boolean {
  try {
    return localStorage.getItem(HIDE_KEY) === new Date().toDateString();
  } catch {
    return false;
  }
}

export function hideToday(): void {
  try {
    localStorage.setItem(HIDE_KEY, new Date().toDateString());
  } catch {
    /* 저장 못 해도 닫기는 한다 */
  }
}
