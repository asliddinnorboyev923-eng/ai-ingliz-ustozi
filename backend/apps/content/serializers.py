from rest_framework import serializers

from apps.content.models import Lesson, LessonSegment, Topic
from apps.practice.models import Choice, Question, Quiz, SpeakingTask, WritingTask


class TopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Topic
        fields = ["slug", "name", "name_uz"]


class SegmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = LessonSegment
        fields = ["order", "kind", "start_seconds", "end_seconds", "text_uz", "text_en"]


class ChoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ["id", "text"]  # to'g'ri javob o'quvchiga yuborilmaydi


class QuestionSerializer(serializers.ModelSerializer):
    choices = ChoiceSerializer(many=True, read_only=True)
    data = serializers.SerializerMethodField()

    class Meta:
        model = Question
        fields = ["id", "order", "kind", "prompt", "prompt_uz", "image_url", "choices", "data"]

    def get_data(self, q: Question):
        if q.kind == Question.Kind.MATCH:
            pairs = q.data.get("pairs", [])
            rights = sorted(p["right"] for p in pairs)  # aralashtirilgan, javobsiz
            return {"left": [p["left"] for p in pairs], "right": rights}
        return {}  # fill: javoblar yashirin


class QuizSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Quiz
        fields = ["slug", "kind", "title", "questions"]


class SpeakingTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = SpeakingTask
        fields = ["id", "order", "kind", "prompt_uz", "prompt_en", "image_url", "max_seconds", "expected_texts"]


class WritingTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = WritingTask
        fields = ["id", "order", "prompt_uz", "prompt_en", "min_sentences", "max_sentences"]


class LessonListSerializer(serializers.ModelSerializer):
    module = serializers.CharField(source="module.title")
    progress = serializers.SerializerMethodField()

    class Meta:
        model = Lesson
        fields = ["slug", "title", "title_en", "order", "module", "duration_seconds", "progress"]

    def get_progress(self, lesson):
        prog = self.context.get("progress", {}).get(lesson.id)
        return {"watched_percent": prog.watched_percent, "completed": prog.completed} if prog else None


class LessonDetailSerializer(serializers.ModelSerializer):
    topics = TopicSerializer(many=True, read_only=True)
    segments = SegmentSerializer(many=True, read_only=True)
    quizzes = QuizSerializer(many=True, read_only=True)
    speaking_tasks = SpeakingTaskSerializer(many=True, read_only=True)
    writing_tasks = WritingTaskSerializer(many=True, read_only=True)
    dialog_cards = serializers.SerializerMethodField()

    class Meta:
        model = Lesson
        fields = [
            "slug",
            "title",
            "title_en",
            "video_url",
            "duration_seconds",
            "vocabulary",
            "topics",
            "segments",
            "quizzes",
            "speaking_tasks",
            "writing_tasks",
            "dialog_cards",
        ]

    def get_dialog_cards(self, lesson):
        return lesson.script.get("dialog_cards", [])
