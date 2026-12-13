from rest_framework import serializers

from apps.practice.models import QuizAttempt, SpeakingAttempt, WritingSubmission


class QuizAttemptSerializer(serializers.ModelSerializer):
    score_10 = serializers.FloatField(read_only=True)

    class Meta:
        model = QuizAttempt
        fields = ["id", "score", "max_score", "score_10", "answers", "created_at"]


class SpeakingAttemptSerializer(serializers.ModelSerializer):
    feedback_audio_url = serializers.SerializerMethodField()

    class Meta:
        model = SpeakingAttempt
        fields = [
            "id",
            "task",
            "status",
            "transcript",
            "scores",
            "overall",
            "errors",
            "persona",
            "feedback_text",
            "feedback_audio_url",
            "duration_seconds",
            "teacher_score",
            "teacher_comment",
            "created_at",
            "error_message",
        ]

    def get_feedback_audio_url(self, obj):
        if not obj.feedback_audio:
            return None
        request = self.context.get("request")
        url = obj.feedback_audio.url
        return request.build_absolute_uri(url) if request else url


class WritingSubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WritingSubmission
        fields = [
            "id",
            "task",
            "text",
            "status",
            "errors",
            "scores",
            "overall",
            "persona",
            "feedback_text",
            "corrected_text",
            "teacher_score",
            "teacher_comment",
            "created_at",
            "error_message",
        ]
