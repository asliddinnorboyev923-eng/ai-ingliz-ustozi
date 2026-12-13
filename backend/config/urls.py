from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.accounts import school_views, teacher_views
from apps.accounts import views as accounts
from apps.billing import views as billing
from apps.content import views as content
from apps.exams import views as exams
from apps.parents import views as parents
from apps.practice import views as practice
from apps.tutor import views as tutor


def health(request):
    return JsonResponse(
        {
            "ok": True,
            "providers": {"llm": settings.LLM_PROVIDER, "stt": settings.STT_PROVIDER, "tts": settings.TTS_PROVIDER},
        }
    )


api = [
    path("health", health),
    # Kirish
    path("auth/teacher/login", accounts.teacher_login),
    path("auth/student/login", accounts.student_login),
    path("auth/logout", accounts.logout),
    path("auth/me", accounts.me),
    path("classrooms/<str:code>/students", accounts.classroom_by_code),
    path("me/persona", accounts.set_persona),
    path("me/limits", tutor.my_limits),
    path("me/history", practice.my_history),
    # Darslar
    path("lessons", content.lesson_list),
    path("lessons/<slug:slug>", content.lesson_detail),
    path("lessons/<slug:slug>/progress", content.lesson_progress),
    path("lessons/<slug:slug>/ask", tutor.ask),
    # Mashqlar
    path("quizzes/<slug:slug>/submit", practice.quiz_submit),
    path("speaking/tasks/<int:task_id>/submit", practice.speaking_submit),
    path("speaking/attempts/<int:pk>", practice.speaking_detail),
    path("writing/tasks/<int:task_id>/submit", practice.writing_submit),
    path("writing/submissions/<int:pk>", practice.writing_detail),
    # O'qituvchi
    path("teacher/classes", teacher_views.classes),
    path("teacher/classes/<int:pk>", teacher_views.class_overview),
    path("teacher/classes/<int:pk>/students", teacher_views.add_student),
    path("teacher/classes/<int:pk>/class-mode", teacher_views.class_mode),
    path("teacher/classes/<int:pk>/qr.svg", teacher_views.class_qr),
    path("teacher/classes/<int:pk>/login-cards", teacher_views.login_cards),
    path("teacher/students/<int:pk>", teacher_views.student_detail),
    path("teacher/students/<int:pk>/reset-pin", teacher_views.reset_pin),
    path("teacher/students/<int:pk>/parent-link", teacher_views.parent_link),
    path("teacher/review/<str:kind>/<int:pk>", teacher_views.review),
    path("teacher/pilot-metrics", teacher_views.pilot_metrics),
    # Maktab admini
    path("school/overview", school_views.overview),
    path("school/classrooms", school_views.create_classroom),
    path("school/classrooms/<int:pk>", school_views.update_classroom),
    # Ota-ona
    path("consent/<str:code>", parents.consent),
    path("telegram/webhook/<str:secret>", parents.telegram_webhook),
    # Mock imtihon
    path("exams", exams.exam_list),
    path("exams/<slug:slug>/start", exams.exam_start),
    path("exams/attempts/<int:attempt_id>", exams.attempt_detail),
    path("exams/attempts/<int:attempt_id>/sections/<int:section_id>", exams.section_submit),
    # To'lov
    path("billing/plans", billing.plans),
    path("billing/quote", billing.quote),
    path("billing/checkout", billing.checkout),
    path("billing/fake/<str:external_id>", billing.fake_payment),
    # Hujjat
    path("schema", SpectacularAPIView.as_view(), name="schema"),
    path("docs", SpectacularSwaggerView.as_view(url_name="schema")),
]

urlpatterns = [path("admin/", admin.site.urls), path("api/", include(api))]
if settings.DEBUG or not settings.USE_S3:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
