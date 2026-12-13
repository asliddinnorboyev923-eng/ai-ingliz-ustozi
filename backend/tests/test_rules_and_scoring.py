from ai import rules
from apps.practice import scoring


def topics(text):
    return [e["topic"] for e in rules.check_text(text)]


def test_to_be_errors():
    errs = rules.check_text("I is a student. He are tall.")
    corr = [e["correction"] for e in errs]
    assert "I am" in corr and "He is" in corr
    assert all(e["explanation_uz"] for e in errs)


def test_articles_and_exceptions():
    assert "articles" in topics("This is a apple.")
    assert "articles" not in topics("This is a university.")
    assert "articles" not in topics("It is an hour.")


def test_present_simple_and_have_got():
    t = topics("He play football. She have got a cat.")
    assert "present-simple" in t and "have-got" in t


def test_years_old_and_mechanics():
    errs = rules.check_text("i am eleven years")
    kinds = {e["topic"] for e in errs}
    assert {"numbers-age", "capital-letters", "punctuation"} <= kinds


def test_clean_text_has_no_errors():
    assert rules.check_text("Hello! My name is Aziz. I am eleven years old. I have got a sister.") == []


def test_apply_corrections():
    text = "I is happy."
    assert rules.apply_corrections(text, rules.check_text(text)) == "I am happy."


def test_count_sentences():
    assert rules.count_sentences("Hi. I am Ali! Are you ok?") == 3


def test_score_expected_perfect_and_partial():
    perfect = scoring.score_expected("Hello, nice to meet you", ["Hello! Nice to meet you!"], 2.0)
    assert perfect["overall"] >= 9
    partial = scoring.score_expected("Hello nice", ["Hello! Nice to meet you!"], 2.0)
    assert partial["overall"] < perfect["overall"]
    assert partial["errors"]


def test_score_expected_picks_best_variant_and_numbers():
    r = scoring.score_expected("I get up at 7", ["I get up at six.", "I get up at seven."], 2.0)
    assert r["overall"] >= 9
    r2 = scoring.score_expected("I'm a student", ["I am a student."], 1.5)
    assert r2["overall"] >= 9
