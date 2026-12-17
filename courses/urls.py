# ไฟล์ courses/urls.py (ฉบับเต็ม)
from django.urls import path
from . import views

app_name = "courses"

urlpatterns = [
    path("", views.CourseListView.as_view(), name="list"),
    path("add/",
         views.CourseCreateView.as_view(), name="create"),
    path("code/<slug:code>/",
         views.course_by_code, name="code"),
    path("<int:course_id>/",
         views.CourseDetailView.as_view(), name="detail"),
    path("<int:course_id>/edit/",
         views.CourseUpdateView.as_view(), name="update"),
    path("<int:course_id>/delete/",
         views.CourseDeleteView.as_view(), name="delete"),
    path("<int:course_id>/toggle/",
         views.CourseToggleView.as_view(), name="toggle"),
    path("category/<slug:slug>/",
         views.CategoryCourseListView.as_view(),
         name="category"),
    path("<int:course_id>/materials/add/",
         views.MaterialCreateView.as_view(),
         name="material-create"),
    path("my/", views.my_courses, name="my"),
    path("<int:course_id>/enroll/",
         views.EnrollView.as_view(), name="enroll"),
    path("json/", views.course_json, name="json"),
]
