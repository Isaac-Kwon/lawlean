// UI strings: English is the source, Korean is optional. Statute text is never translated.
const ko: Record<string, string> = {
  "Laws": "법령",
  "Statistics": "통계",
  "Contains phrases (comma separated)": "포함 어구 (쉼표로 구분)",
  "Excludes phrases": "제외 어구",
  "Norm kinds": "규범 종류",
  "Law categories": "법령 종류",
  "Count": "집계",
  "articles": "조문",
  "laws": "법령",
  "By law category": "법령 종류별",
  "By law": "법령별",
  "Matching articles": "일치하는 조문",
  "Only the first rows are shown.": "앞부분만 표시합니다.",
  "kind": "종류",
  "norms": "규범",
  "law_uid": "법령 ID",
  "law_title": "법령",
  "article": "조문",
  "title": "제목",
  "Jobs": "작업",
  "Start a job": "작업 시작",
  "Stage": "단계",
  "Preset": "프리셋",
  "Delete preset": "프리셋 삭제",
  "Parameters (JSON)": "매개변수 (JSON)",
  "Laws (ids, empty for all)": "법령 (ID, 비우면 전체)",
  "Articles (ids)": "조문 (ID)",
  "Submit": "제출",
  "Preset name": "프리셋 이름",
  "Save preset": "프리셋 저장",
  "Confirm model job": "모델 작업 확인",
  "This stage calls a model and may cost money.": "이 단계는 모델을 호출하며 비용이 들 수 있습니다.",
  "Scope": "범위",
  "all": "전체",
  "Model": "모델",
  "stage default": "단계 기본값",
  "Send": "보내기",
  "Cancel": "취소",
  "Status": "상태",
  "Progress": "진행",
  "Run": "실행",
  "failed": "실패",
  "Resume": "이어서 실행",
  "Log": "로그",
  "Runs": "실행 기록",
  "current": "채택됨",
  "Adopt": "채택",
  "Words": "용어",
  "Theme": "화면 테마",
  "system": "시스템",
  "light": "밝게",
  "dark": "어둡게",
  "Language": "언어",
  "Loading…": "불러오는 중…",
  "Search law titles": "법령 제목 검색",
  "All kinds": "모든 종류",
  "Only laws with sym results": "sym 결과가 있는 법령만",
  "Title": "제목",
  "Kind": "종류",
  "Articles": "조문 수",
  "Effective": "시행일",
  "Results": "결과",
  "No results": "결과 없음",
  "Data": "데이터",
  "Not found": "찾을 수 없음",
  "Structure": "편제",
  "Pick an article in the tree.": "트리에서 조문을 고르세요.",
  "deleted": "삭제",
  "Promulgated": "공포일",
  "Issued": "발령일",
  "Ministry": "소관부처",
  "Parent and subordinate laws": "상위·하위 법령",
  "Previous article": "이전 조",
  "Next article": "다음 조",
  "References": "참조",
  "Cites": "이 조문이 가리키는 곳",
  "Cited by": "이 조문을 가리키는 곳",
  "Delegations": "위임",
  "None": "없음",
  "ambiguous": "모호함",
  "missing target": "대상 없음",
  "Norms": "규범",
  "No analysis for this article.": "이 조문의 분석 결과가 없습니다.",
  "No Lean for this article.": "이 조문의 Lean 코드가 없습니다.",
  "Analysis failed for this article.": "이 조문의 분석에 실패했습니다.",
  "not located": "원문 위치 미확인",
  "Skipped": "건너뜀",
  "Symbols used": "사용한 기호",
  "Sanctions": "제재",
  "Deemings": "간주",
  "subject": "주체",
  "condition": "요건",
  "act": "행위",
  "exemption": "면제",
  "alternative": "대체 이행",
  "object": "대상",
  "target": "상대",
  "note": "비고",
  "Variant": "표기",
  "pure": "순수",
  "human": "설명 포함",
  "Show <<term>> names": "<<용어>>로 보기",
  "Conversion table": "변환표",
  "Term": "용어",
  "Identifier": "식별자",
  "Search a word": "단어 검색",
  "Word": "단어",
  "Search": "검색",
  "Frequent defined terms": "자주 쓰이는 정의어",
  "Frequent symbols": "자주 쓰이는 기호",
  "Uses": "사용 수",
  "Defined terms": "정의어",
  "Lean options": "Lean 선택지",
  "Defined in": "정의 위치",
  "Used in": "사용 위치",
  "arity": "항 수",
  "Show Lean": "Lean 보기",
  "Hide Lean": "Lean 숨기기",
};

type Lang = "en" | "ko";

function initial(): Lang {
  try {
    if (localStorage.getItem("lawlean-viewer:lang") === "ko") return "ko";
  } catch {
    // storage may be blocked
  }
  return "en";
}

export const i18n = $state({ lang: initial() });

export function setLang(lang: Lang): void {
  i18n.lang = lang;
  document.documentElement.lang = lang;
  try {
    localStorage.setItem("lawlean-viewer:lang", lang);
  } catch {
    // storage may be blocked
  }
}

export const t = (key: string): string => (i18n.lang === "ko" ? (ko[key] ?? key) : key);
export const koreanStrings: Readonly<Record<string, string>> = ko;
