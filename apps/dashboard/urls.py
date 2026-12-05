from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.home, name="home"),
    path("kontent/", views.content, name="content"),
    path("kontent/yangi/<str:model_key>/", views.content_create, name="content_create"),
    path("kontent/<str:model_key>/<int:pk>/tahrir/", views.content_edit, name="content_edit"),
    path("kontent/<str:model_key>/<int:pk>/ochirish/", views.content_delete, name="content_delete"),
    path("toifalar/", views.categories_hub, name="categories"),
    path("toifalar/<str:kind>/", views.category_list, name="category_list"),
    path("toifalar/<str:kind>/yangi/", views.category_create, name="category_create"),
    path("toifalar/<str:kind>/<int:pk>/tahrir/", views.category_edit, name="category_edit"),
    path("toifalar/<str:kind>/<int:pk>/ochirish/", views.category_delete, name="category_delete"),
    path("elon-toifalari/", views.announcement_categories, name="announcement_categories"),
    path("elon-toifalari/yangi/", views.announcement_category_create, name="announcement_category_create"),
    path("elon-toifalari/<int:pk>/tahrir/", views.announcement_category_edit, name="announcement_category_edit"),
    path("elon-toifalari/<int:pk>/ochirish/", views.announcement_category_delete, name="announcement_category_delete"),
    path("galereya/<int:pk>/surat-qoshish/", views.gallery_image_add, name="gallery_image_add"),
    path("galereya/surat/<int:pk>/ochirish/", views.gallery_image_delete, name="gallery_image_delete"),
    path("foydalanuvchilar/", views.users_list, name="users"),
    path("foydalanuvchilar/<int:pk>/huquq/", views.user_role, name="user_role"),
    path("foydalanuvchilar/<int:pk>/parol/", views.user_password_reset, name="user_password_reset"),
    path("tekshiruv/", views.review_queue, name="review"),
    path("suratlar/", views.media_review, name="media"),
    path("manbalar/", views.sources, name="sources"),
    path("statistika/", views.analytics, name="analytics"),
    path("statistika/eksport/", views.analytics_export, name="analytics_export"),
    path("murojaatlar/", views.messages_list, name="messages"),
    path("audit/", views.audit_log, name="audit"),
    path("profil/", views.profile, name="profile"),
    path("amal/<str:model_key>/<int:pk>/<str:action>/", views.workflow_action, name="workflow_action"),
    path("media/<int:pk>/<str:action>/", views.media_action, name="media_action"),
    path("surat-nomzod/<int:pk>/fayl/", views.private_image, name="private_image"),
    path("surat-nomzod/<int:pk>/<str:action>/", views.image_review_action, name="image_review_action"),
    path("murojaat/<int:pk>/holat/", views.message_status, name="message_status"),
]
