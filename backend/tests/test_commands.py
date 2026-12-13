import csv
import importlib.util
from pathlib import Path

import pytest
from django.core.management import call_command

pytestmark = pytest.mark.django_db


def test_persona_check_passes():
    call_command("persona_check")


def test_compare_models(tmp_path):
    src = tmp_path / "in.csv"
    src.write_text(
        'group,skill,text,teacher_score\nC,writing,"In my opinion, school is important. However, '
        'homework is too much.",6\n',
        encoding="utf-8",
    )
    out = tmp_path / "out.csv"
    call_command("compare_models", str(src), "--out", str(out))
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["teacher"] == "6.0" and rows[0]["cheap"] and rows[0]["strong"]


def test_stt_spike_wer():
    path = Path(__file__).resolve().parents[2] / "spikes" / "stt" / "run.py"
    spec = importlib.util.spec_from_file_location("stt_run", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.wer("My name is Ali", "my name is ali") == 0
    assert mod.wer("My name is Ali", "my name Ali") == 0.25


@pytest.mark.django_db
def test_loader_keeps_or_sets_video_url(tmp_path):
    import yaml

    from apps.content.loader import load_lesson
    from apps.content.models import Lesson

    src = Path(__file__).resolve().parents[2] / "content" / "lessons" / "a-01.yaml"
    data = yaml.safe_load(src.read_text(encoding="utf-8"))
    Lesson.objects.filter(slug="a-01").update(video_url="https://cdn.example/old.mp4")
    path = tmp_path / "a-01.yaml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    assert load_lesson(path).video_url == "https://cdn.example/old.mp4"  # YAML'da yo'q: saqlanadi
    data["video_url"] = "https://cdn.example/a-01.mp4"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    assert load_lesson(path).video_url == "https://cdn.example/a-01.mp4"
