import math
from dataclasses import dataclass, field

import pytest



# ===== 참조 구현 (실제 함수가 있으면 이 부분을 import로 교체) =====
@dataclass
class LoadResult:
    records: dict = field(default_factory=dict)   # {이름: 점수}
    skipped: list = field(default_factory=list)   # [(줄 번호, 이유)]
    error: str | None = None                      # 파일 자체 문제


def load_scores(path) -> LoadResult:
    res = LoadResult()
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
        res.error = f"파일을 찾을 수 없습니다: {path}"
        return res

    for no, line in enumerate(lines, start=1):
        cells = line.split(",")
        if no == 1:
            if cells != ["name", "score"]:
                res.skipped.append((no, "헤더가 name,score가 아닙니다"))
            continue
        if not line.strip():
            continue
        if len(cells) != 2:
            res.skipped.append((no, f"칸 개수가 2개가 아닙니다({len(cells)}개)"))
            continue
        name, raw = cells[0].strip(), cells[1].strip()
        if raw == "":
            res.skipped.append((no, "점수가 비어 있습니다"))
            continue
        try:
            score = float(raw)
        except ValueError:
            res.skipped.append((no, f"점수가 숫자가 아닙니다: {raw}"))
            continue
        if math.isnan(score) or not (0 <= score <= 100):
            res.skipped.append((no, f"점수가 범위(0~100)를 벗어났습니다: {raw}"))
            continue
        if name in res.records:
            res.skipped.append((no, f"이름이 중복됩니다: {name}"))
            continue
        res.records[name] = score
    return res


# ===== 테스트 =====
HEADER = "name,score\n"


@pytest.fixture
def write(tmp_path):
    def _write(body, header=HEADER):
        p = tmp_path / "scores.csv"
        p.write_text(header + body, encoding="utf-8")
        return p
    return _write


def reasons(res):
    return {no: why for no, why in res.skipped}


# ---------- 정상 ----------
def test_정상_파일은_모두_읽는다(write):
    res = load_scores(write("kim,80\nlee,95.5\n"))
    assert res.records == {"kim": 80.0, "lee": 95.5}
    assert res.skipped == [] and res.error is None


def test_헤더만_있으면_빈_결과(write):
    res = load_scores(write(""))
    assert res.records == {} and res.skipped == [] and res.error is None


def test_빈_줄은_무시한다(write):
    res = load_scores(write("kim,80\n\nlee,90\n"))
    assert set(res.records) == {"kim", "lee"} and res.skipped == []


# ---------- 1. 경로 ----------
def test_없는_파일(tmp_path):
    res = load_scores(tmp_path / "nope.csv")
    assert res.records == {}
    assert res.error and "찾을 수 없" in res.error


def test_폴더를_주어도_멈추지_않는다(tmp_path):
    res = load_scores(tmp_path)
    assert res.error and "찾을 수 없" in res.error


# ---------- 2. 형식 ----------
@pytest.mark.parametrize(
    "header", ["Name,Score\n", "name;score\n", "name\n", "name,score,x\n", "\n"]
)
def test_헤더가_틀리면_1번째_줄을_알린다(write, header):
    res = load_scores(write("kim,80\n", header=header))
    assert "헤더" in reasons(res)[1]


def test_헤더가_틀려도_나머지는_읽는다(write):
    res = load_scores(write("kim,80\n", header="foo,bar\n"))
    assert res.records == {"kim": 80.0}


@pytest.mark.parametrize("bad", ["kim", "kim,80,extra", "kim,80,"])
def test_칸이_2개가_아니면_줄_번호를_알린다(write, bad):
    res = load_scores(write(f"lee,90\n{bad}\npark,70\n"))
    assert list(reasons(res)) == [3]
    assert "칸" in reasons(res)[3]
    assert set(res.records) == {"lee", "park"}


# ---------- 3. 값의 범위 ----------
@pytest.mark.parametrize("raw", ["0", "100", "0.0", "100.0", "50", "99.99", "0.01"])
def test_경계값_통과(write, raw):
    res = load_scores(write(f"kim,{raw}\n"))
    assert res.records == {"kim": float(raw)} and res.skipped == []


@pytest.mark.parametrize(
    "raw", ["-1", "-0.01", "100.01", "101", "1000", "inf", "-inf", "nan"]
)
def test_범위_밖은_건너뛴다(write, raw):
    res = load_scores(write(f"kim,{raw}\n"))
    assert res.records == {}
    assert "범위" in reasons(res)[2]


@pytest.mark.parametrize("raw", ["abc", "八十", "80점", "8 0", "1.2.3"])
def test_숫자가_아니면_건너뛴다(write, raw):
    res = load_scores(write(f"kim,{raw}\n"))
    assert res.records == {}
    assert "숫자" in reasons(res)[2]


# ---------- 4. 결측 ----------
@pytest.mark.parametrize("row", ["kim,", "kim,   "])
def test_점수가_비어_있다고_알린다(write, row):
    res = load_scores(write(f"{row}\nlee,90\n"))
    assert "비어" in reasons(res)[2]
    assert res.records == {"lee": 90.0}


# ---------- 5. 중복 ----------
def test_중복_이름을_알린다(write):
    res = load_scores(write("kim,80\nlee,70\nkim,90\n"))
    assert "중복" in reasons(res)[4]
    assert res.records["kim"] == 80.0
    assert list(res.records) == ["kim", "lee"]


def test_세_번_나오면_둘_다_보고(write):
    res = load_scores(write("kim,1\nkim,2\nkim,3\n"))
    assert sorted(reasons(res)) == [3, 4]


def test_앞_행이_건너뛰어졌다면_중복이_아니다(write):
    res = load_scores(write("kim,abc\nkim,80\n"))
    assert res.records == {"kim": 80.0}
    assert list(reasons(res)) == [2]


def test_대소문자가_다르면_다른_이름(write):
    assert len(load_scores(write("Kim,80\nkim,90\n")).records) == 2


# ---------- 6. 보고 ----------
def test_건너뛴_줄은_번호와_이유가_있다(write):
    res = load_scores(write("kim,80\nlee,abc\npark,\nchoi,120\nkim,5\nbad\n"))
    assert [no for no, _ in res.skipped] == [3, 4, 5, 6, 7]
    assert all(isinstance(no, int) and why.strip() for no, why in res.skipped)


def test_문제가_섞여도_정상_행은_살아남는다(write):
    res = load_scores(write("a,10\nb,x\nc,20\nd,\ne,30\n"))
    assert list(res.records) == ["a", "c", "e"]
    assert len(res.skipped) == 2


def test_한_줄은_한_번만_보고한다(write):
    res = load_scores(write("kim,-5\n"))
    assert [no for no, _ in res.skipped] == [2]