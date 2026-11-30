from django.urls import path
from . import views
from . import views_auth
from . import views_quanly
from django.urls import path


urlpatterns = [
    path("", views.home, name="home"),
    path("api/chat/", views.chat_api, name="chat_api"),
    path("api/linhkien/export/", views.export_linhkien, name="export_linhkien"),
    path("dang-ky/", views_auth.dang_ky, name="dang_ky"),
    path("dang-nhap/", views_auth.dang_nhap, name="dang_nhap"),
    path("dang-xuat/", views_auth.dang_xuat, name="dang_xuat"),
    path("quan-ly/", views_quanly.quan_ly_list, name="quan_ly"),
    path("quan-ly/them/", views_quanly.quan_ly_them, name="quan_ly_them"),
    path("quan-ly/<int:pk>/sua/", views_quanly.quan_ly_sua, name="quan_ly_sua"),
    path("quan-ly/<int:pk>/xoa/", views_quanly.quan_ly_xoa, name="quan_ly_xoa"),
    path("quan-ly/dong-bo-lai/", views_quanly.quan_ly_reindex, name="quan_ly_reindex"),
]