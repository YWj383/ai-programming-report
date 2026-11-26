
import pytest
from load_scores import load_scores


# 1. 정상 입력 테스트
def test_normal_scores(tmp_path):
    file = tmp_path / "scores.csv"
    file.write_text(
        "이름,점수\n"
        "김철수,90\n"
        "이영희,80\n",
        encoding="utf-8"
    )

    kept, skipped = load_scores(file)

    assert kept == [("김철수", 90), ("이영희", 80)]
    assert skipped == []


# 2. 점수가 정수가 아닌 경우
def test_invalid_integer(tmp_path):
    file = tmp_path / "scores.csv"
    file.write_text(
        "이름,점수\n"
        "김철수,abc\n",
        encoding="utf-8"
    )

    kept, skipped = load_scores(file)

    assert kept == []
    assert skipped == [
        (2, "김철수,abc", "점수가 정수가 아님")
    ]


# 3. 점수 범위 초과 테스트
@pytest.mark.parametrize("score", [-1, 101])
def test_score_out_of_range(tmp_path, score):
    file = tmp_path / "scores.csv"
    file.write_text(
        f"이름,점수\n김철수,{score}\n",
        encoding="utf-8"
    )

    kept, skipped = load_scores(file)

    assert kept == []
    assert skipped[0][2] == "점수가 0~100 밖"


# 4. 경계값 테스트 (0점, 100점)
@pytest.mark.parametrize("score", [0, 100])
def test_boundary_scores(tmp_path, score):
    file = tmp_path / "scores.csv"
    file.write_text(
        f"이름,점수\n김철수,{score}\n",
        encoding="utf-8"
    )

    kept, skipped = load_scores(file)

    assert kept == [("김철수", score)]
    assert skipped == []


# 5. 이름이 비어 있는 경우
def test_empty_name(tmp_path):
    file = tmp_path / "scores.csv"
    file.write_text(
        "이름,점수\n,90\n",
        encoding="utf-8"
    )

    kept, skipped = load_scores(file)

    assert kept == []
    assert skipped[0][2] == "이름이 비어 있음"


# 6. 점수가 비어 있는 경우
def test_empty_score(tmp_path):
    file = tmp_path / "scores.csv"
    file.write_text(
        "이름,점수\n김철수,\n",
        encoding="utf-8"
    )

    kept, skipped = load_scores(file)

    assert kept == []
    assert skipped[0][2] == "점수가 비어 있음"


# 7. 열 개수가 2개가 아닌 경우
@pytest.mark.parametrize("row", [
    "김철수",
    "김철수,90,추가내용"
])
def test_wrong_column_count(tmp_path, row):
    file = tmp_path / "scores.csv"
    file.write_text(
        f"이름,점수\n{row}\n",
        encoding="utf-8"
    )

    kept, skipped = load_scores(file)

    assert kept == []
    assert skipped[0][2] == "열 개수가 2가 아님"


# 8. 빈 줄 테스트
def test_blank_line(tmp_path):
    file = tmp_path / "scores.csv"
    file.write_text(
        "이름,점수\n"
        "\n"
        "김철수,90\n",
        encoding="utf-8"
    )

    kept, skipped = load_scores(file)

    assert kept == [("김철수", 90)]
    assert skipped == []


# 9. 파일이 존재하지 않는 경우
def test_file_not_found():
    with pytest.raises(FileNotFoundError):
        load_scores("없는파일.csv")
