// SPDX-License-Identifier: Apache-2.0
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { isoDate, parseSource, unitHash } from "../src/lawtext";
import { RAW, StaticSource, type Fetch } from "../src/static";
import { lawGoKr } from "../src/uid";
import { BASE, fileFetch, fixtureSource, sources } from "./helpers";

const ACT = "L011357";
const actFile = join(sources, "legalize-kr", "kr", "개인정보보호법", "법률.md");

/** The fixtures with the act's source file replaced. */
const altered = async (change: (text: string) => string | null): Promise<StaticSource> => {
  const fetch: Fetch = async (url) => {
    if (!url.startsWith(RAW) || !decodeURIComponent(url).endsWith("법률.md")) return fileFetch(url);
    const text = change(await readFile(actFile, "utf8"));
    return text === null ? new Response("", { status: 404 }) : new Response(text);
  };
  return new StaticSource(BASE, fetch);
};

describe("locator", () => {
  it("normalizes text the way the pipeline parser does", () => {
    const law = parseSource([
      "---", "공포일자: '2020-01-01'", "시행일자: 2020.3.1", "---", "# 법", "## 제1장 총칙 <개정 2020.1.1>",
      "##### 제2조의2 (정의)  ", "본문　 이어짐 <개정 2020.1.1>", "**①** 첫 항", "  1의2\\. 호\t 내용", "    가. 목", "둘째 줄",
      "## 부칙", "##### 제9조 (부칙 조문)",
    ].join("\r\n"), "L1");
    expect([law.promulgated, law.effective]).toEqual(["2020-01-01", "2020-03-01"]);
    expect([...law.units.keys()]).toEqual(["L1.A2_2", "L1.A2_2.P1", "L1.A2_2.P1.I1_2", "L1.A2_2.P1.I1_2.S1"]);
    expect(law.units.get("L1.A2_2")![0]).toMatchObject({ title: "정의", text: "본문 이어짐", path: { 장: "제1장 총칙" } });
    expect(law.units.get("L1.A2_2.P1.I1_2")![0]!.text).toBe("호 내용");
    expect(law.units.get("L1.A2_2.P1.I1_2.S1")![0]!.text).toBe("목 둘째 줄");
  });

  it("uses the original of a replaced date and rejects impossible ones", () => {
    const law = parseSource("---\n발령일자: 1970-01-01\n발령일자원문: '19650203'\n---\n", "R1");
    expect(law.promulgated).toBe("1965-02-03");
    expect(isoDate("2020-02-30")).toBeNull();
  });

  it("hashes an article with its heading", async () => {
    expect(await unitHash("article", "목적", "본문")).not.toBe(await unitHash("article", "", "본문"));
    expect(await unitHash("item", "ignored", "a")).toBe("ca978112ca1bbdca");
  });
});

describe("text from the source", () => {
  it("shows text and citation words when dates and hashes agree", async () => {
    const a = (await fixtureSource().article(`${ACT}.A15`))!;
    expect(a.textStatus).toBe("ok");
    expect(a.article.title).toBe("개인정보의 수집ㆍ이용");
    expect(a.cites.map((e) => e.surface).sort()).toEqual(["대통령령으로 정하", "제1항제1호"]);
  });

  it("hides only the unit whose text differs", async () => {
    const a = (await (await altered((t) => t.replace("동의를 받은 경우", "동의를 얻은 경우"))).article(`${ACT}.A15`))!;
    const [p1] = a.article.children;
    expect([a.textStatus, p1!.textStatus, p1!.children[0]!.textStatus, p1!.children[0]!.text]).toEqual(["differs", "ok", "differs", ""]);
  });

  it("hides every text of another version, keeping the numbers", async () => {
    const s = await altered((t) => t.replace("시행일자: 2027-03-09", "시행일자: 2028-01-01"));
    const a = (await s.article(`${ACT}.A15`))!;
    expect(a.textStatus).toBe("differs");
    expect(a.article.children.map((c) => [c.uid, c.text])).toEqual([[`${ACT}.A15.P1`, ""], [`${ACT}.A15.P2`, ""], [`${ACT}.A15.P3`, ""]]);
    expect(a.cites.every((e) => e.surface === "")).toBe(true);
    expect((await s.lawTree(ACT))!.divisions).toEqual([]);
  });

  it("says when the source cannot be read", async () => {
    const tree = (await (await altered(() => null)).lawTree(ACT))!;
    expect(tree.textStatus).toBe("unavailable");
    expect(tree.root.children.map((c) => c.label)).toContain("제15조");
    expect(tree.lawUrl).toBe("https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq=289415");
    expect(decodeURIComponent(lawGoKr({ law_uid: "R1", title: "가 나", mst: null }))).toBe("https://www.law.go.kr/행정규칙/가나");
  });
});
